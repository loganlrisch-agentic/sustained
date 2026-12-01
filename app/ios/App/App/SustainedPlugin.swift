import Foundation
import UIKit
import Capacitor
import StoreKit
import AuthenticationServices
import CryptoKit

/// The app's own native plugin, registered in CapacitorView.swift.
/// Subscriptions use StoreKit 2: Apple verifies every transaction on the device, so no receipt server is needed.
/// Sign in with Apple returns an identity token that the web layer exchanges for a Supabase session.
@objc(SustainedPlugin)
public class SustainedPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "SustainedPlugin"
    public let jsName = "Sustained"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "getProducts", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "purchase", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "restore", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "entitlements", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "manageSubscriptions", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "signInWithApple", returnType: CAPPluginReturnPromise)
    ]

    private var updates: Task<Void, Never>?
    fileprivate var appleFlow: AppleSignInFlow?

    override public func load() {
        // Renewals, refunds, and purchases approved later (Ask to Buy) arrive here.
        updates = Task.detached { [weak self] in
            for await result in Transaction.updates {
                if case .verified(let transaction) = result { await transaction.finish() }
                let active = await SustainedPlugin.activeEntitlements()
                await MainActor.run { self?.notifyListeners("entitlements", data: ["active": active]) }
            }
        }
    }

    deinit { updates?.cancel() }

    // MARK: - Subscriptions

    @objc func getProducts(_ call: CAPPluginCall) {
        let ids = call.getArray("ids", String.self) ?? []
        Task {
            do {
                let products = try await Product.products(for: ids)
                var list: [[String: Any]] = []
                for product in products { list.append(await SustainedPlugin.describe(product)) }
                call.resolve(["products": list])
            } catch {
                call.reject("Could not load products: \(error.localizedDescription)")
            }
        }
    }

    @objc func purchase(_ call: CAPPluginCall) {
        guard let id = call.getString("id") else { call.reject("Missing product id"); return }
        Task {
            do {
                guard let product = try await Product.products(for: [id]).first else { call.reject("Product not found"); return }
                switch try await product.purchase() {
                case .success(let verification):
                    switch verification {
                    case .verified(let transaction):
                        await transaction.finish()
                        call.resolve(["status": "purchased", "active": await SustainedPlugin.activeEntitlements()])
                    case .unverified:
                        call.reject("The purchase could not be verified.")
                    }
                case .pending:
                    call.resolve(["status": "pending"])
                case .userCancelled:
                    call.resolve(["status": "cancelled"])
                @unknown default:
                    call.resolve(["status": "unknown"])
                }
            } catch {
                call.reject(error.localizedDescription)
            }
        }
    }

    @objc func restore(_ call: CAPPluginCall) {
        Task {
            do { try await AppStore.sync() } catch { call.reject(error.localizedDescription); return }
            call.resolve(["active": await SustainedPlugin.activeEntitlements()])
        }
    }

    @objc func entitlements(_ call: CAPPluginCall) {
        Task { call.resolve(["active": await SustainedPlugin.activeEntitlements()]) }
    }

    @objc func manageSubscriptions(_ call: CAPPluginCall) {
        Task { @MainActor in
            guard let scene = self.bridge?.viewController?.view.window?.windowScene else { call.reject("No window"); return }
            do {
                try await AppStore.showManageSubscriptions(in: scene)
                call.resolve()
            } catch {
                call.reject(error.localizedDescription)
            }
        }
    }

    static func activeEntitlements() async -> [[String: Any]] {
        var out: [[String: Any]] = []
        for await result in Transaction.currentEntitlements {
            guard case .verified(let transaction) = result, transaction.revocationDate == nil else { continue }
            var entry: [String: Any] = ["id": transaction.productID]
            if let expires = transaction.expirationDate { entry["expires"] = expires.timeIntervalSince1970 * 1000 }
            out.append(entry)
        }
        return out
    }

    static func describe(_ product: Product) async -> [String: Any] {
        var info: [String: Any] = [
            "id": product.id,
            "title": product.displayName,
            "description": product.description,
            "price": product.displayPrice,
            "priceValue": NSDecimalNumber(decimal: product.price).doubleValue,
            "currency": product.priceFormatStyle.currencyCode
        ]
        if let subscription = product.subscription {
            info["period"] = ["unit": unitName(subscription.subscriptionPeriod.unit), "value": subscription.subscriptionPeriod.value]
            if let intro = subscription.introductoryOffer {
                info["intro"] = [
                    "mode": modeName(intro.paymentMode),
                    "price": intro.displayPrice,
                    "priceValue": NSDecimalNumber(decimal: intro.price).doubleValue,
                    "unit": unitName(intro.period.unit),
                    "value": intro.period.value,
                    "periods": intro.periodCount,
                    "eligible": await subscription.isEligibleForIntroOffer
                ]
            }
        }
        return info
    }

    static func unitName(_ unit: Product.SubscriptionPeriod.Unit) -> String {
        switch unit {
        case .day: return "day"
        case .week: return "week"
        case .month: return "month"
        case .year: return "year"
        default: return "period"
        }
    }

    static func modeName(_ mode: Product.SubscriptionOffer.PaymentMode) -> String {
        switch mode {
        case .freeTrial: return "freeTrial"
        case .payAsYouGo: return "payAsYouGo"
        case .payUpFront: return "payUpFront"
        default: return "other"
        }
    }

    // MARK: - Sign in with Apple

    @objc func signInWithApple(_ call: CAPPluginCall) {
        let nonce = call.getString("nonce") ?? ""
        DispatchQueue.main.async {
            let request = ASAuthorizationAppleIDProvider().createRequest()
            request.requestedScopes = [.email]
            if !nonce.isEmpty {
                // Apple gets the SHA-256 of the nonce; the server gets the raw nonce and checks that they match.
                request.nonce = SHA256.hash(data: Data(nonce.utf8)).map { String(format: "%02x", $0) }.joined()
            }
            let flow = AppleSignInFlow(call: call, plugin: self)
            self.appleFlow = flow
            let controller = ASAuthorizationController(authorizationRequests: [request])
            controller.delegate = flow
            controller.presentationContextProvider = flow
            controller.performRequests()
        }
    }
}

final class AppleSignInFlow: NSObject, ASAuthorizationControllerDelegate, ASAuthorizationControllerPresentationContextProviding {
    let call: CAPPluginCall
    weak var plugin: SustainedPlugin?

    init(call: CAPPluginCall, plugin: SustainedPlugin) {
        self.call = call
        self.plugin = plugin
    }

    func presentationAnchor(for controller: ASAuthorizationController) -> ASPresentationAnchor {
        if let window = plugin?.bridge?.viewController?.view.window { return window }
        return ASPresentationAnchor()
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithAuthorization authorization: ASAuthorization) {
        defer { plugin?.appleFlow = nil }
        guard let credential = authorization.credential as? ASAuthorizationAppleIDCredential,
              let tokenData = credential.identityToken,
              let token = String(data: tokenData, encoding: .utf8) else {
            call.reject("Apple didn't return an identity token.")
            return
        }
        let code = credential.authorizationCode.flatMap { String(data: $0, encoding: .utf8) } ?? ""
        call.resolve(["identityToken": token, "authorizationCode": code, "user": credential.user, "email": credential.email ?? ""])
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithError error: Error) {
        defer { plugin?.appleFlow = nil }
        if let authError = error as? ASAuthorizationError, authError.code == .canceled {
            call.reject("Sign in was canceled.", "CANCELED")
            return
        }
        call.reject(error.localizedDescription)
    }
}

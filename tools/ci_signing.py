#!/usr/bin/env python3
"""App Store signing for CI without a Mac or a registered device.

  setup:   creates an Apple Distribution certificate and an App Store provisioning profile with the
           App Store Connect API key, installs both on this runner, and switches the App target to
           manual signing with them.
  cleanup: deletes the profile and revokes the certificate. Builds already uploaded are not affected,
           because Apple re-signs App Store and TestFlight builds.

Env: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8, TEAM_ID, BUNDLE_ID, RUNNER_TEMP, GITHUB_ENV, GITHUB_RUN_ID
"""
import base64, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

API = "https://api.appstoreconnect.apple.com/v1"
TMP = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
STATE = TMP / "ci_signing.json"


def token():
    import jwt
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
                      os.environ["ASC_KEY_P8"], algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw.decode(errors="replace")}


def errtext(d):
    return "; ".join(x.get("detail") or x.get("title", "") for x in d.get("errors", [])) or json.dumps(d)[:400]


def sh(*a, **k):
    subprocess.run(a, check=True, **k)


def setup():
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID

    team, bundle, run = os.environ["TEAM_ID"], os.environ["BUNDLE_ID"], os.environ.get("GITHUB_RUN_ID", str(int(time.time())))

    # 1. the app's bundle ID record
    # Apple's API sometimes answers 500 for a while: retry, and fall back to listing every bundle ID
    ids, st, d = [], 0, {}
    for attempt in range(6):
        path = f"/bundleIds?filter[identifier]={bundle}&limit=20" if attempt % 2 == 0 else "/bundleIds?limit=200&fields[bundleIds]=identifier"
        st, d = call("GET", path)
        ids = [x for x in d.get("data", []) if x.get("attributes", {}).get("identifier") == bundle]
        if st == 200 and ids:
            break
        if st < 500:
            break
        print(f"Apple answered {st}; retrying in 20 s", flush=True)
        time.sleep(20)
    if st != 200 or not ids:
        sys.exit(f"::error::Bundle ID {bundle} isn't registered under Identifiers at developer.apple.com ({st}: {errtext(d)})")
    bundle_rid = ids[0]["id"]

    # 2. a fresh key and an Apple Distribution certificate
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    csr = (x509.CertificateSigningRequestBuilder()
           .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"Sustained CI {run}")]))
           .sign(key, hashes.SHA256()))
    csr_pem = csr.public_bytes(serialization.Encoding.PEM).decode()
    body = {"data": {"type": "certificates", "attributes": {"certificateType": "DISTRIBUTION", "csrContent": csr_pem}}}
    st, d = call("POST", "/certificates", body)
    if st == 409:
        # Apple allows only a few distribution certificates. Leftovers can only come from runs that were killed
        # before cleanup (this account has no Mac making its own), so revoke them and try once more.
        print("::warning::Distribution certificate limit reached; revoking old certificates and retrying.")
        _, lst = call("GET", "/certificates?filter[certificateType]=DISTRIBUTION&limit=50")
        for c in lst.get("data", []):
            call("DELETE", f"/certificates/{c['id']}")
        st, d = call("POST", "/certificates", body)
    if st not in (200, 201):
        sys.exit(f"::error::Couldn't create a distribution certificate ({st}: {errtext(d)})")
    cert_id = d["data"]["id"]
    cert = x509.load_der_x509_certificate(base64.b64decode(d["data"]["attributes"]["certificateContent"]))
    state = {"cert": cert_id}
    STATE.write_text(json.dumps(state))

    # 3. an App Store provisioning profile for the app, tied to that certificate
    name = f"Sustained CI AppStore {run}"
    st, d = call("POST", "/profiles", {"data": {"type": "profiles", "attributes": {"name": name, "profileType": "IOS_APP_STORE"},
        "relationships": {"bundleId": {"data": {"type": "bundleIds", "id": bundle_rid}},
                          "certificates": {"data": [{"type": "certificates", "id": cert_id}]}}}})
    if st not in (200, 201):
        sys.exit(f"::error::Couldn't create an App Store provisioning profile ({st}: {errtext(d)})")
    state["profile"] = d["data"]["id"]
    STATE.write_text(json.dumps(state))
    uuid = d["data"]["attributes"]["uuid"]
    content = base64.b64decode(d["data"]["attributes"]["profileContent"])
    for folder in ("Library/MobileDevice/Provisioning Profiles", "Library/Developer/Xcode/UserData/Provisioning Profiles"):
        p = Path.home() / folder
        p.mkdir(parents=True, exist_ok=True)
        (p / f"{uuid}.mobileprovision").write_bytes(content)

    # 4. put the key and certificate in a temporary keychain codesign can use
    pw = base64.b64encode(os.urandom(18)).decode()
    enc = (serialization.PrivateFormat.PKCS12.encryption_builder().kdf_rounds(50000)
           .key_cert_algorithm(pkcs12.PBES.PBESv1SHA1And3KeyTripleDESCBC).hmac_hash(hashes.SHA1()).build(pw.encode()))
    p12 = TMP / "ci_signing.p12"
    p12.write_bytes(pkcs12.serialize_key_and_certificates(b"Sustained CI", key, cert, None, enc))
    kc = str(TMP / "ci_signing.keychain-db")
    sh("security", "create-keychain", "-p", pw, kc)
    sh("security", "set-keychain-settings", "-lut", "21600", kc)
    sh("security", "unlock-keychain", "-p", pw, kc)
    sh("security", "import", str(p12), "-k", kc, "-P", pw, "-T", "/usr/bin/codesign", "-T", "/usr/bin/security")
    wwdr = TMP / "AppleWWDRCAG3.cer"
    try:
        urllib.request.urlretrieve("https://www.apple.com/certificateauthority/AppleWWDRCAG3.cer", wwdr)
        subprocess.run(["security", "import", str(wwdr), "-k", kc], check=False)
    except Exception as e:
        print(f"::warning::Couldn't fetch Apple's intermediate certificate ({e}); relying on the runner's copy.")
    sh("security", "set-key-partition-list", "-S", "apple-tool:,apple:,codesign:", "-s", "-k", pw, kc, stdout=subprocess.DEVNULL)
    existing = subprocess.run(["security", "list-keychains", "-d", "user"], capture_output=True, text=True).stdout
    others = [x.strip().strip('"') for x in existing.splitlines() if x.strip()]
    sh("security", "list-keychains", "-d", "user", "-s", kc, *others)
    p12.unlink()

    # 5. manual signing for the App target only (package targets like Capacitor stay as they are)
    pbx = Path("App.xcodeproj/project.pbxproj")
    s = pbx.read_text()
    n = 0

    def fix(m):
        nonlocal n
        block = m.group(0)
        if "CODE_SIGN_ENTITLEMENTS" not in block:
            return block
        n += 1
        block = re.sub(r"CODE_SIGN_STYLE = \w+;", "CODE_SIGN_STYLE = Manual;", block)
        block = re.sub(r"\n\s*(DEVELOPMENT_TEAM|PROVISIONING_PROFILE_SPECIFIER|\"?CODE_SIGN_IDENTITY(\[sdk=iphoneos\*\])?\"?) = [^;]*;", "", block)
        return block.replace("CODE_SIGN_STYLE = Manual;", f'CODE_SIGN_STYLE = Manual;\n\t\t\t\tCODE_SIGN_IDENTITY = "Apple Distribution";\n'
                             f'\t\t\t\tDEVELOPMENT_TEAM = {team};\n\t\t\t\tPROVISIONING_PROFILE_SPECIFIER = "{name}";')

    s = re.sub(r"buildSettings = \{.*?\n\t\t\t\};", fix, s, flags=re.S)
    if not n:
        sys.exit("::error::Couldn't find the App target's signing settings in project.pbxproj")
    pbx.write_text(s)

    with open(os.environ.get("GITHUB_ENV", os.devnull), "a") as f:
        f.write(f"PROFILE_NAME={name}\nSIGN_KEYCHAIN={kc}\n")
    print(f"Signing ready: Apple Distribution certificate {cert_id}, profile '{name}', {n} build configurations set to manual.")


def cleanup():
    if not STATE.exists():
        return
    state = json.loads(STATE.read_text())
    if state.get("profile"):
        st, d = call("DELETE", f"/profiles/{state['profile']}")
        print("Deleted the CI provisioning profile." if st in (200, 204) else f"::warning::Couldn't delete the CI profile ({st}: {errtext(d)})")
    if state.get("cert"):
        st, d = call("DELETE", f"/certificates/{state['cert']}")
        print("Revoked the CI certificate." if st in (200, 204) else f"::warning::Couldn't revoke the CI certificate ({st}: {errtext(d)})")
    kc = os.environ.get("SIGN_KEYCHAIN")
    if kc:
        subprocess.run(["security", "delete-keychain", kc], check=False)


if __name__ == "__main__":
    {"setup": setup, "cleanup": cleanup}[sys.argv[1]]()

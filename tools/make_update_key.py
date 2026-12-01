"""Make the Ed25519 key pair that signs JMFolio's update list. Run once, by a maintainer.

    python tools/make_update_key.py

Put the private key into the repository's Actions secrets as UPDATE_SIGNING_KEY (Settings >
Secrets and variables > Actions) and nowhere else; then put the public key into PUBLIC_KEY in
updater.py and release a version with it. Anyone holding the private key can publish updates that
every copy of JMFolio will install, so keep it only in the secret. If it is ever lost, make a new
pair: versions that know only the old public key then need one manual update.
"""
import base64

from Crypto.PublicKey import ECC


def main():
    key = ECC.generate(curve="Ed25519")
    print("Private key, for the UPDATE_SIGNING_KEY secret only:")
    print(base64.b64encode(key.seed).decode())
    print()
    print("Public key, for PUBLIC_KEY in updater.py:")
    print(base64.b64encode(key.public_key().export_key(format="raw")).decode())


if __name__ == "__main__":
    main()

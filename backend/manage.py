"""Setup and housekeeping commands. Run without arguments to see them."""
import datetime
import getpass
import ipaddress
import secrets
import sys

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

import accounts
import db
import privacy

USAGE = """
python backend/manage.py new-key      print a new PRIVACY_KEY for .env
python backend/manage.py setup-db     create the database user, database and tables
python backend/manage.py check-db     check the connection, tables and privacy settings
python backend/manage.py seed         create the test customer and staff accounts (safe to run twice)
python backend/manage.py add-staff    create a real staff account (asks for the password)
python backend/manage.py make-cert    create a local HTTPS certificate in certs/
python backend/manage.py purge        delete records past their keeping time
"""

TABLES = {"users", "sign_in_events", "locks", "notices", "cases"}


def new_key() -> None:
    print("Add this line to .env once. Keep it secret: if it changes, stored data can no longer be read.\n")
    print(f"PRIVACY_KEY={secrets.token_hex(32)}")


def setup_db() -> None:
    wanted = conninfo_to_dict(db.conninfo())
    try:
        db.create_tables()
        print(f"Tables are ready in database '{wanted['dbname']}'.")
        return
    except psycopg.OperationalError:
        print("The database user or database does not exist yet. The PostgreSQL admin sign-in is needed once.")
    admin = input("PostgreSQL admin user [postgres]: ").strip() or "postgres"
    password = getpass.getpass("Password of that admin user (not shown, not saved): ")
    server = make_conninfo(host=wanted["host"], port=wanted["port"], dbname="postgres", user=admin, password=password,
                           connect_timeout=5)
    with psycopg.connect(server, autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (wanted["user"],)).fetchone():
            conn.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(wanted["user"]), sql.Literal(wanted["password"])))
            print(f"Created database user '{wanted['user']}'.")
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (wanted["dbname"],)).fetchone():
            conn.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(wanted["dbname"]), sql.Identifier(wanted["user"])))
            print(f"Created database '{wanted['dbname']}'.")
        conn.execute(sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(sql.Identifier(wanted["dbname"])))
    db.create_tables()
    print("Tables are ready.")


def check_db() -> None:
    wanted = conninfo_to_dict(db.conninfo())
    print(f"Server {wanted['host']}:{wanted['port']}, database '{wanted['dbname']}', user '{wanted['user']}'")
    try:
        with db.connect() as conn:
            version = conn.execute("SHOW server_version").fetchone()["server_version"]
            found = {row["table_name"] for row in conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = current_schema()")}
    except psycopg.OperationalError as error:
        sys.exit(f"No connection: {str(error).strip()}")
    print(f"Connected: PostgreSQL {version}")
    if missing := TABLES - found:
        sys.exit(f"Missing tables: {', '.join(sorted(missing))}. Run: python backend/manage.py setup-db")
    if unset := privacy.problems():
        sys.exit(f"Missing settings in .env: {', '.join(unset)}")
    print("Tables and privacy settings are there. Ready.")


def seed() -> None:
    for line in accounts.seed_users():
        print(line)
    print("These accounts are for local testing only. Delete them before real use.")


def add_staff() -> None:
    email = input("Staff e-mail: ")
    name = input("First name: ")
    password = getpass.getpass(f"Password ({accounts.MIN_PASSWORD} to {accounts.MAX_PASSWORD} characters): ")
    if password != getpass.getpass("Password again: "):
        sys.exit("The two passwords are not the same.")
    made = accounts.create_staff(email, name, password)
    print(f"Staff account ready: {made['email']} (role {made['role']}).")


def make_cert() -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    folder = db.ROOT / "certs"
    folder.mkdir(exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(minutes=5))
            .not_valid_after(now + datetime.timedelta(days=365))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"),
                                                        x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
                           critical=False)
            .sign(key, hashes.SHA256()))
    (folder / "dev-key.pem").write_bytes(key.private_bytes(serialization.Encoding.PEM,
                                                           serialization.PrivateFormat.TraditionalOpenSSL,
                                                           serialization.NoEncryption()))
    (folder / "dev-cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    print(f"Wrote {folder / 'dev-cert.pem'} and dev-key.pem. Keep the key private; certs/ is in .gitignore.")


def purge() -> None:
    for what, count in privacy.purge().items():
        print(f"Deleted {count} {what}.")


if __name__ == "__main__":
    commands = {"new-key": new_key, "setup-db": setup_db, "check-db": check_db, "seed": seed,
                "add-staff": add_staff, "make-cert": make_cert, "purge": purge}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(USAGE)
    try:
        commands[sys.argv[1]]()
    except (RuntimeError, psycopg.Error, accounts.AccountError) as error:
        sys.exit(f"Failed: {str(error).strip()}")

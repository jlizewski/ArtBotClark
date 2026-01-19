from cryptography.fernet import Fernet
from cryptography.fernet import InvalidToken
import base64
import hashlib

def decrypt_key(encrypted_key: bytes, fernet_key: bytes) -> bytes:
    """
    Decrypts an encrypted key using the provided Fernet key.

    Args:
        encrypted_key (bytes): The encrypted key to be decrypted.
        fernet_key (bytes): The Fernet key used for decryption.

    Returns:
        bytes: The decrypted key.
    """
    fernet = Fernet(fernet_key)
    try:
        decrypted_key = fernet.decrypt(encrypted_key)
    except InvalidToken as exc:
        print("Decryption failed: Invalid token.")
        return bytes()
    return decrypted_key

def encrypt_key(decrypted_key: bytes, fernet_key: bytes) -> bytes:
    """
    Encrypts a decrypted key using the provided Fernet key.

    Args:
        decrypted_key (bytes): The decrypted key to be encrypted.
        fernet_key (bytes): The Fernet key used for encryption.

    Returns:
        bytes: The encrypted key.
    """
    fernet = Fernet(fernet_key)
    encrypted_key = fernet.encrypt(decrypted_key)
    return encrypted_key

def _pin_to_fernet_key(pin: str) -> bytes:
    """Derive a Fernet key from the provided PIN."""
    digest = hashlib.sha256(pin.encode('utf-8')).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_key_pin(key: str, pin: str) -> str:
    """
    Encrypts the key string using Fernet where the PIN derives the Fernet key.

    Args:
        key (str): The key to encrypt.
        pin (str): The PIN used to derive the Fernet key.

    Returns:
        str: The encrypted key as a Fernet token (base64 string).
    """
    fernet_key = _pin_to_fernet_key(pin)
    fernet = Fernet(fernet_key)
    token = fernet.encrypt(key.encode('utf-8'))
    return token.decode('utf-8')

def decrypt_key_pin(encrypted_b64: str, pin: str) -> str:
    """
    Decrypts the encrypted key string using Fernet where the PIN derives the Fernet key.

    Args:
        encrypted_b64 (str): The encrypted key as a Fernet token (base64 string).
        pin (str): The PIN used to derive the Fernet key.

    Returns:
        str: The decrypted key.
    """
    fernet_key = _pin_to_fernet_key(pin)
    fernet = Fernet(fernet_key)
    decrypted = fernet.decrypt(encrypted_b64.encode('utf-8'))
    return decrypted.decode('utf-8')
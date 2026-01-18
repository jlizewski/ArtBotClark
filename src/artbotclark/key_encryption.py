from cryptography.fernet import Fernet
from cryptography.fernet import InvalidToken
import base64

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

def encrypt_key_pin(key: str, pin: str) -> str:
    """
    Encrypts the key string using the PIN string with XOR.

    Args:
        key (str): The key to encrypt.
        pin (str): The PIN used for encryption.

    Returns:
        str: The encrypted key as base64 string.
    """
    key_bytes = key.encode('utf-8')
    pin_bytes = pin.encode('utf-8')
    repeated_pin = (pin_bytes * (len(key_bytes) // len(pin_bytes) + 1))[:len(key_bytes)]
    encrypted = bytes(a ^ b for a, b in zip(key_bytes, repeated_pin))
    return base64.b64encode(encrypted).decode('utf-8')

def decrypt_key_pin(encrypted_b64: str, pin: str) -> str:
    """
    Decrypts the encrypted key string using the PIN string.

    Args:
        encrypted_b64 (str): The encrypted key as base64 string.
        pin (str): The PIN used for decryption.

    Returns:
        str: The decrypted key.
    """
    encrypted = base64.b64decode(encrypted_b64)
    pin_bytes = pin.encode('utf-8')
    repeated_pin = (pin_bytes * (len(encrypted) // len(pin_bytes) + 1))[:len(encrypted)]
    decrypted = bytes(a ^ b for a, b in zip(encrypted, repeated_pin))
    return decrypted.decode('utf-8')
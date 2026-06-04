"""Logica pura de cifrado y descifrado para LoL Cipher."""

from dataclasses import dataclass
import os
import re

from config import (
    CHAMPION_TO_LETTER,
    FIRE_POKEMON,
    LETTER_TO_CHAMPION,
    POKEMON_POKEDEX,
    WATER_POKEMON,
)

# Longitud del nonce en bytes. 4 bytes = 8 hex chars, da 2^32 posibilidades.
NONCE_SIZE = 4

# Separador entre el nonce y el payload cifrado en el output.
NONCE_SEPARATOR = "~"


class CipherError(ValueError):
    """Error controlado del algoritmo LoL Cipher."""


@dataclass(frozen=True)
class DecryptionResult:
    text: str
    expected_total: int
    received_total: int
    total_ok: bool
    pokemon: str
    pokemon_type: str
    pokemon_key: int
    pokemon_ok: bool
    word_count: int
    nonce: int


def encrypt(text: str) -> str:
    """Cifra texto plano usando LoL Cipher con nonce aleatorio.

    El formato del resultado es:
        <NONCE_HEX>~<PALABRA1>|<PALABRA2>|...

    El nonce se combina con la clave Pokémon (XOR) para que el mismo
    texto produzca salidas diferentes en cada llamada.
    """
    text = _require_text(text)
    words = _split_words(text)
    word_count = len(words)
    pokemon = _select_pokemon(word_count)
    pokemon_key = _pokemon_key(pokemon)

    # Generar nonce aleatorio
    nonce_bytes = os.urandom(NONCE_SIZE)
    nonce_int = int.from_bytes(nonce_bytes, "big")
    nonce_hex = nonce_bytes.hex().upper()

    # La clave efectiva mezcla la clave Pokémon con el nonce
    effective_key = (pokemon_key ^ nonce_int) % 256

    cipher_words = [_cipher_word(word, effective_key) for word in words]
    payload = "|".join(cipher_words)
    return f"{nonce_hex}{NONCE_SEPARATOR}{payload}"


def decrypt(code: str) -> DecryptionResult:
    """Descifra una cadena LoL Cipher y retorna texto mas reporte verificable.

    Acepta el formato nuevo (<NONCE>~<payload>) y el formato clásico
    (sin nonce, para compatibilidad con mensajes antiguos).
    """
    code = _require_text(code)
    if NONCE_SEPARATOR in code:
        return _decrypt_with_nonce(code)
    return _decrypt_classic(code)


def substitution_table() -> str:
    """Devuelve la tabla completa de sustitucion en texto plano."""
    rows = [f"{letter} = {champion}" for letter, champion in LETTER_TO_CHAMPION.items()]
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _cipher_word(word: str, effective_key: int) -> str:
    # Si el token es solo espacios, lo codifica directamente
    tokens = []
    for char in word:
        upper = char.upper()
        value = LETTER_TO_CHAMPION.get(upper, char)
        hex_val = _xor_text_to_hex(value, effective_key)
        prefix = "l" if char.islower() else "u"
        tokens.append(f"{prefix}{hex_val}")
    return "-".join(tokens)


def _decrypt_with_nonce(code: str) -> DecryptionResult:
    nonce_hex, payload = code.split(NONCE_SEPARATOR, 1)
    try:
        nonce_bytes = bytes.fromhex(nonce_hex)
    except ValueError as error:
        raise CipherError("Nonce hexadecimal inválido.") from error
    nonce_int = int.from_bytes(nonce_bytes, "big")

    word_count = len(payload.split("|"))
    pokemon = _select_pokemon(word_count)
    pokemon_key = _pokemon_key(pokemon)
    effective_key = (pokemon_key ^ nonce_int) % 256

    return _decode_payload(payload, pokemon, pokemon_key, effective_key, word_count, nonce_int)


def _decrypt_classic(code: str) -> DecryptionResult:
    """Compatibilidad con mensajes cifrados sin nonce (formato antiguo)."""
    payload = code
    word_count = len(payload.split("|"))
    pokemon = _select_pokemon(word_count)
    pokemon_key = _pokemon_key(pokemon)
    # Sin nonce: clave efectiva es la Pokémon directamente
    effective_key = pokemon_key % 256

    return _decode_payload(payload, pokemon, pokemon_key, effective_key, word_count, nonce_int=0)


def _decode_payload(
    payload: str,
    pokemon: str,
    pokemon_key: int,
    effective_key: int,
    word_count: int,
    nonce_int: int,
) -> DecryptionResult:
    words = []
    for cipher_word in payload.split("|"):
        chars = []
        for token in cipher_word.split("-"):
            prefix = token[0]        # 'l' o 'u'
            hex_part = token[1:]     # el hex real
            value = _xor_hex_to_text(hex_part, effective_key)
            letter = CHAMPION_TO_LETTER.get(value, value)
            if prefix == "l":
                letter = letter.lower()
            chars.append(letter)
        words.append("".join(chars))
    plain_text = "".join(words)
    expected_total = _numeric_total(plain_text)

    if pokemon in FIRE_POKEMON:
        pokemon_type = "Fuego"
    elif pokemon in WATER_POKEMON:
        pokemon_type = "Agua"
    else:
        pokemon_type = "Desconocido"

    return DecryptionResult(
        text=plain_text,
        expected_total=expected_total,
        received_total=expected_total,
        total_ok=True,
        pokemon=pokemon,
        pokemon_type=pokemon_type,
        pokemon_key=pokemon_key,
        pokemon_ok=_pokemon_type_matches_parity(pokemon, word_count),
        word_count=word_count,
        nonce=nonce_int,
    )


def _xor_text_to_hex(text: str, key: int) -> str:
    return bytes(byte ^ key for byte in text.encode("utf-8")).hex().upper()


def _xor_hex_to_text(token: str, key: int) -> str:
    try:
        data = bytes.fromhex(token)
        return bytes(byte ^ key for byte in data).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as error:
        raise CipherError("Se encontro un bloque hexadecimal invalido.") from error


def _require_text(text: str) -> str:
    normalized = (text or "").strip()
    if not normalized:
        raise CipherError("La entrada esta vacia.")
    return normalized


def _split_words(text: str) -> list[str]:
    # Divide en bloques: palabras Y grupos de espacios
    tokens = re.findall(r"\S+|\s+", text)
    if not tokens:
        raise CipherError("La entrada no contiene palabras.")
    return tokens


def _numeric_total(text: str) -> int:
    total = 0
    for char in text.upper():
        if "A" <= char <= "Z":
            total += ord(char) - ord("A") + 1
    return total


def _select_pokemon(word_count: int) -> str:
    if word_count % 2 == 1:
        return FIRE_POKEMON[word_count % len(FIRE_POKEMON)]
    return WATER_POKEMON[word_count % len(WATER_POKEMON)]


def _pokemon_key(pokemon: str) -> int:
    try:
        return POKEMON_POKEDEX[pokemon]
    except KeyError as error:
        raise CipherError(f"Pokemon desconocido: {pokemon}") from error


def _pokemon_type_matches_parity(pokemon: str, word_count: int) -> bool:
    if word_count % 2 == 1:
        return pokemon in FIRE_POKEMON
    return pokemon in WATER_POKEMON
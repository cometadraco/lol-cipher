"""Bot de Discord para LoL Cipher."""

from io import BytesIO
import os

import discord
from discord.ext import commands
from dotenv import load_dotenv

from cipher import CipherError, decrypt, encrypt, substitution_table


COMMAND_PREFIX = "!"
DISCORD_MESSAGE_LIMIT = 2000

WELCOME_TEXT = """Bienvenido a LoL Cipher.

Este bot usa sustitucion por campeones, clave Pokemon dinamica y bloques hexadecimales con XOR. La salida final queda limpia: solo bloques hexadecimales separados por guiones y barras.

Comandos:
!cifrar tu texto
!descifrar codigo_cifrado
!tabla
!ayuda
"""

HELP_TEXT = """Comandos disponibles:

!start - Muestra la bienvenida.
!cifrar texto - Cifra el texto indicado.
Ejemplo: !cifrar ab ca

!descifrar codigo - Descifra un token LoL Cipher.
Ejemplo: !descifrar 735E585A495256-7449525A55555A-775E5E64685255-7A534952

!tabla - Muestra la tabla completa de sustitucion.
!ayuda - Muestra esta ayuda.
"""


async def send_text_result(
    ctx: commands.Context,
    title: str,
    text: str,
    filename: str,
) -> None:
    inline_message = f"{title}:\n```text\n{text}\n```"
    if len(inline_message) <= DISCORD_MESSAGE_LIMIT:
        await ctx.send(inline_message)
        return

    file_data = BytesIO(text.encode("utf-8"))
    await ctx.send(
        f"{title}: el resultado es muy largo para Discord, lo envie como archivo.",
        file=discord.File(file_data, filename=filename),
    )


def build_bot() -> commands.Bot:
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents, help_command=None)

    @bot.event
    async def on_ready() -> None:
        print(f"Bot conectado como {bot.user}")

    @bot.command(name="start")
    async def start(ctx: commands.Context) -> None:
        await ctx.send(WELCOME_TEXT)

    @bot.command(name="ayuda")
    async def help_command(ctx: commands.Context) -> None:
        await ctx.send(HELP_TEXT)

    @bot.command(name="cifrar")
    async def cipher_command(ctx: commands.Context, *, text: str = "") -> None:
        try:
            encrypted = encrypt(text)
        except CipherError as error:
            await ctx.send(f"No pude cifrar el mensaje: {error}")
            return

        await send_text_result(ctx, "Mensaje cifrado", encrypted, "mensaje_cifrado.txt")

    @bot.command(name="descifrar")
    async def decipher_command(ctx: commands.Context, *, code: str = "") -> None:
        try:
            result = decrypt(code)
        except CipherError as error:
            await ctx.send(f"No pude descifrar el mensaje: {error}")
            return

        total_status = "OK" if result.total_ok else "FALLO"
        pokemon_status = "OK" if result.pokemon_ok else "FALLO"

        report = (
            f"Texto descifrado:\n{result.text}\n\n"
            "Reporte de verificacion:\n"
            f"- Palabras: {result.word_count}\n"
            f"- Valor total recibido: {result.received_total}\n"
            f"- Valor total recalculado: {result.expected_total} ({total_status})\n"
            f"- Pokemon: {result.pokemon} ({result.pokemon_type}, clave XOR: {result.pokemon_key}, {pokemon_status})"
        )
        await send_text_result(ctx, "Texto descifrado", report, "mensaje_descifrado.txt")

    @bot.command(name="tabla")
    async def table_command(ctx: commands.Context) -> None:
        await send_text_result(ctx, "Tabla LoL Cipher", substitution_table(), "tabla_lol_cipher.txt")

    return bot


def main() -> None:
    load_dotenv()
    bot_token = os.getenv("DISCORD_TOKEN") or os.getenv("BOT_TOKEN")

    if not bot_token:
        raise RuntimeError(
            "Falta DISCORD_TOKEN. Crea un archivo .env con DISCORD_TOKEN=tu_token."
        )

    bot = build_bot()
    bot.run(bot_token)


if __name__ == "__main__":
    main()

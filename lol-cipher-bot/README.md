# LoL Cipher Bot para Discord

Bot de Discord en Python 3.11+ que cifra y descifra mensajes con el algoritmo propio **LoL Cipher** usando `discord.py`.

La version actual usa el formato clasico con bloques hexadecimales. La salida ya no muestra el valor numerico ni el Pokemon al final.

## Instalacion

1. Entra a la carpeta del proyecto:

```bash
cd lol-cipher-bot
```

2. Crea y activa un entorno virtual:

```bash
python -m venv .venv
.venv\Scripts\activate
```

3. Instala dependencias:

```bash
pip install -r requirements.txt
```

4. Crea tu archivo `.env` a partir de la plantilla:

```bash
copy .env.example .env
```

5. Edita `.env` y coloca el token de tu bot de Discord:

```env
DISCORD_TOKEN=tu_token_real
```

6. Ejecuta el bot:

```bash
python main.py
```

## Crear el bot en Discord

1. Ve a <https://discord.com/developers/applications>.
2. Crea una aplicacion nueva.
3. En la seccion **Bot**, crea el bot y copia el token.
4. Activa **Message Content Intent** en la seccion **Privileged Gateway Intents**.
5. En **OAuth2 > URL Generator**, marca:
   - `bot`
   - permisos: `Send Messages`, `Read Message History`, `View Channels`
6. Abre la URL generada e invita el bot a tu servidor.

## Comandos

El prefijo del bot es `!`.

- `!start` muestra la bienvenida.
- `!cifrar texto` cifra el texto indicado.
- `!descifrar codigo` descifra un mensaje LoL Cipher.
- `!tabla` muestra la tabla completa de sustitucion.
- `!ayuda` muestra comandos y ejemplos.

Ejemplos:

```text
!cifrar hola mundo
!descifrar 735E585A495256-7449525A55555A-775E5E64685255-7A534952
```

## Algoritmo LoL Cipher

### Ciclo 1: sustitucion por campeones

Cada letra se reemplaza por un campeon de League of Legends. Las vocales usan campeonas femeninas:

- A = Ahri
- E = Elise
- I = Irelia
- O = Orianna
- U = Zyra

Las consonantes usan campeones masculinos. Por ejemplo:

- B = Brand
- C = Corki
- L = Lee_Sin
- X = Xin_Zhao
- Z = Zed

Cada nombre de campeon pasa por una capa XOR y se muestra como hexadecimal.

### Valor numerico

Cada letra vale segun su posicion en el alfabeto: A=1, B=2, ..., Z=26. El bot suma los valores de todas las letras del mensaje.

### Marcador Pokemon y clave dinamica

El bot cuenta las palabras:

- Si la cantidad es impar, usa un Pokemon de tipo Fuego.
- Si la cantidad es par, usa un Pokemon de tipo Agua.

El indice se calcula con:

```text
cantidad_palabras % len(lista)
```

El numero de la Pokedex del Pokemon elegido funciona como clave XOR. No se muestra en la salida: el bot lo recalcula contando las palabras cifradas.

### Capa hexadecimal

Cada letra del mensaje se transforma primero en su campeon. Luego cada campeon se cifra con XOR usando el numero de la Pokedex del Pokemon elegido y se codifica en hexadecimal.

## Formato de salida

```text
bloques_hexadecimales
```

Ejemplo:

```text
735E585A495256-7449525A55555A-775E5E64685255-7A534952
```

## Descifrado y verificacion

Al descifrar, el bot:

1. Lee los bloques hexadecimales y cuenta las palabras cifradas.
2. Elige internamente el Pokemon y usa su numero de Pokedex para revertir el XOR.
3. Convierte los nombres de campeones otra vez a letras.
4. Recalcula total y Pokemon para emitir el reporte de verificacion.

## Archivos

- `main.py`: handlers async del bot de Discord.
- `cipher.py`: logica pura del cifrado y descifrado.
- `config.py`: constantes, mapas y Pokemon.
- `.env.example`: plantilla de configuracion.
- `requirements.txt`: dependencias.
- `README.md`: instrucciones y explicacion.

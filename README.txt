MISIÓN ECO-RETO - PROYECTO FLASK

REQUISITOS
- Windows 10/11
- Python 3.10 o posterior
- Visual Studio Code (opcional)

INSTALACIÓN EN WINDOWS
1. Descomprime Mision_Eco_Reto.zip.
2. Abre la carpeta Mision_Eco_Reto en Visual Studio Code.
3. Abre Terminal > Nueva terminal.
4. Crea un entorno virtual:
   py -m venv venv
5. Actívalo:
   .\venv\Scripts\activate
6. Instala Flask:
   pip install -r requirements.txt
7. Ejecuta:
   py app.py
8. Abre en el navegador:
   http://127.0.0.1:5000

PRIMER USO
- Selecciona "Regístrate aquí".
- Crea una cuenta con tu nombre, correo y contraseña (mínimo 6 caracteres).
- Al registrarte entrarás al panel de Eco-Reto.
- Presiona "Marcar como realizado" para completar cada reto y ganar puntos.
- Cada reto se puede completar una sola vez por cuenta.

BASE DE DATOS
El archivo eco_reto.db se crea automáticamente al ejecutar app.py.
Guarda usuarios, retos y actividades completadas.

IMPORTANTE
- Para una publicación real en internet, cambia SECRET_KEY por una clave privada larga.
- Este proyecto es una base educativa. Antes de usarlo públicamente conviene añadir protección CSRF,
  límites de intentos de acceso y configuración de producción.
- No compartas tu contraseña ni publiques datos personales reales en una demostración escolar.


PUBLICAR EN RENDER (DEMO)
- Sube el contenido de esta carpeta a un repositorio de GitHub.
- En Render crea un Web Service conectado al repositorio.
- Build Command: pip install -r requirements.txt
- Start Command: gunicorn app:app
- Runtime: Python 3
- Agrega la variable de entorno SECRET_KEY con una frase larga y privada.
- Importante: esta versión utiliza SQLite. El disco de un servicio gratuito de Render
  es temporal; los usuarios y puntos pueden perderse al reiniciar o volver a desplegar.
  Para conservar datos de forma duradera, cambiaremos SQLite por una base PostgreSQL
  con almacenamiento persistente antes de usarla como proyecto definitivo.

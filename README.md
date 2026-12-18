<p align="center">
  <img
    src="./assets/portada-passforge.svg"
    alt="PassForge — Generador criptográfico en Python"
    width="100%"
  />
</p>

<p align="center">
  Generador criptográfico de código abierto para <strong>contraseñas</strong>, <strong>passphrases</strong> y <strong>tokens</strong>.<br/>
  Hecho con Python (<code>secrets</code> / Flask) y Astro, con respaldo offline mediante Web Crypto API.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/Flask-API-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask" />
  <img src="https://img.shields.io/badge/Astro-Frontend-BC52EE?style=for-the-badge&logo=astro&logoColor=white" alt="Astro" />
  <img src="https://img.shields.io/badge/Licencia-MIT-2ea44f?style=for-the-badge" alt="Licencia MIT" />
</p>

---

## Características

- **Contraseñas (`12–128`):** conjuntos configurables, exclusión de caracteres ambiguos (`I, l, 1, O, 0`) y símbolos seguros para shells/URLs.
- **Passphrases (`4–16` palabras):** lista local de **1,151 palabras** en español (ASCII), separador configurable, capitalización y número opcional.
- **Tokens Dev:** `hex`, `urlsafe` (`16–64` bytes) y `uuid4`.
- **Paridad offline:** si la API no responde, cambia automáticamente a `crypto.getRandomValues()` y `crypto.randomUUID()`.
- **Cero custodia:** sin base de datos, `Cache-Control: no-store` e historial efímero solo en RAM (últimos 5 ítems).

---

## Inicio rápido

```bash
# 1. Dependencias Python
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 2. API Flask (http://127.0.0.1:5000)
python -m flask --app backend.passforge.app run --debug

# 3. Frontend Astro (http://localhost:4321)
cd frontend && npm install && npm run dev

# 4. Consola CLI (opcional)
python -m src.cli
```

Para conectar el frontend a una API remota, define `PUBLIC_API_URL` en `frontend/.env` (ver `frontend/.env.example`).

---

## API REST

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/health` | Estado del servicio |
| `POST` | `/api/passwords` | Genera contraseñas (`length`, `lowercase`, `uppercase`, `digits`, `symbols`, `exclude_ambiguous`, `safe_symbols`) |
| `POST` | `/api/passphrases` | Genera frases de paso (`words`, `separator`, `capitalize`, `include_number`) |
| `POST` | `/api/tokens` | Genera tokens (`format`, `bytes_length`) |

> Todas las rutas `POST /api/*` comparten *rate limiting* por IP, validación estricta (`400` fuera de rango) y `OPTIONS` para CORS.

---

## Pruebas

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s backend/tests -v
```

También compatible con `pytest` (`48` pruebas unitarias y de integración).

---

## Estructura

```text
passforge/
├── api/index.py             # Entrypoint serverless (Vercel)
├── backend/
│   ├── passforge/           # app.py, routes.py, generator.py, wordlist.py
│   └── tests/test_api.py    # Pruebas de integración HTTP
├── frontend/
│   └── src/
│       ├── components/      # PasswordGenerator, PasswordManagerGuide, Snowfall
│       ├── lib/             # crypto.ts, wordlist.ts (respaldo Web Crypto)
│       ├── layouts/         # Layout.astro
│       ├── pages/           # index.astro
│       └── styles/          # global.css
├── legacy/generator_v1.py   # Implementación educativa original (random)
├── src/                     # CLI y wrappers de compatibilidad
└── tests/test_generator.py  # Pruebas unitarias del generador
```

---

## Evolución (`v1` → `v2`)

| | v1 (legacy) | v2 (actual) |
|---|---|---|
| Aleatoriedad | `random` (Mersenne Twister) | `secrets` / Web Crypto API |
| Longitud | 10 / sin límite | `12–128` (rechaza fuera de rango en API) |
| Modos | Solo contraseñas | Contraseñas, passphrases y tokens |
| Arquitectura | Script acoplado | API Flask + Frontend Astro + CLI |
| Seguridad HTTP | Ninguna | CSP, HSTS, `no-store`, CORS y *rate limiting* |

---

## Seguridad

- **CSPRNG real:** `secrets` / `uuid4` en Python y Web Crypto API en el navegador.
- **Privacidad:** todo se genera en memoria y nada se almacena en disco, `localStorage` ni `sessionStorage`.
- **Entropía teórica:** los tiempos estimados asumen `10¹¹` intentos/s y sirven solo como referencia orientativa.

---

## Autor y licencia

**Josué Chacae** · Distribuido bajo [Licencia MIT](LICENSE).

<p>
  <a href="https://josuechacae.dev"><img src="https://img.shields.io/badge/Portafolio-josuechacae.dev-0f766e?style=flat-square" alt="Portafolio" /></a>
  <a href="https://www.linkedin.com/in/chacae-josue"><img src="https://img.shields.io/badge/LinkedIn-Josué_Chacae-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn" /></a>
  <a href="https://github.com/chacaejosue"><img src="https://img.shields.io/badge/GitHub-chacaejosue-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub" /></a>
</p>

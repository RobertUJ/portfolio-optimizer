# Optimizador de portafolios

Servicio en Python que recibe los retornos diarios de un universo de activos y devuelve el portafolio óptimo como API REST. Corre en AWS Lambda detrás de API Gateway, con infraestructura en AWS CDK y CI/CD en GitHub Actions. Incluye una página web para probarlo sin `curl`.

## 1. Servicio y URL pública

URL: `https://yt1ow23i6a.execute-api.us-east-1.amazonaws.com`

La URL es `https://`: API Gateway no atiende HTTP sin cifrar. El `curl` del enunciado funciona cambiando solo la URL:

```bash
curl -X POST https://yt1ow23i6a.execute-api.us-east-1.amazonaws.com/optimize-portfolio \
  -H "Content-Type: multipart/form-data" \
  -F "file=@data/returns.csv" \
  -F "risk_level=1.0" \
  -F "max_weight=0.15"
```

```json
{ "optimal_portfolio": { "SPY US Equity": 0.1, "FTEC US Equity": 0.15, "KOMP US Equity": 0.0, "...": 0.0 } }
```

| Ruta | Para qué |
|---|---|
| `POST /optimize-portfolio` | El servicio del enunciado. Campo opcional `model`: `markowitz` (por defecto) o `cvar`. |
| `GET /` | Página para subir el CSV y ver pesos, métricas y una gráfica de barras. |
| `GET /docs` | Documentación OpenAPI generada por FastAPI. |
| `GET /health` | Verificación de salud. |

La respuesta incluye todos los tickers del CSV, en su orden, con pesos redondeados a 6 decimales. Los errores llevan siempre la forma `{"error": {"code": "...", "message": "..."}}`: 422 para errores de negocio (parámetros fuera de rango, CSV inválido, restricciones imposibles), 413 para archivos de más de 4 MB y 500 si el solver falla o hay un error inesperado. Los retornos deben ser decimales diarios entre -1 y 10: un archivo de precios o de porcentajes se rechaza con 422.

## 2. Método de optimización y por qué

**Markowitz (media-varianza) con restricción de riesgo**, resuelto con cvxpy y el solver Clarabel:

```
maximizar    μᵀw
sujeto a     ‖A w‖₂ ≤ risk_level          (volatilidad anual del portafolio)
             Σ wᵢ = 1                     (totalmente invertido)
             0 ≤ wᵢ ≤ max_weight          (solo largos, con tope por activo)
```

- `μ` es el retorno medio diario por 252, y `A = sqrt(252 / (T − 1)) × (R − media)`, de modo que `AᵀA = Σ`, la covarianza muestral anualizada.
- **Criterio de optimalidad: máximo retorno esperado sujeto a un tope de riesgo.** Es la lectura directa de los dos parámetros del enunciado: `risk_level` es un nivel máximo de riesgo y `max_weight` un peso máximo, y ambos son restricciones. Lo que queda por decidir es qué se maximiza, y para un inversionista con un riesgo tolerado definido eso es el retorno.
- **Por qué Markowitz por defecto:** la volatilidad es la métrica de riesgo más conocida y la que un cliente interpreta sin explicación. El problema es convexo, así que el óptimo es global y se resuelve en milisegundos, y la formulación cabe en cuatro líneas que se pueden revisar.
- **Por qué la restricción va en forma de norma:** es equivalente a `wᵀΣw ≤ risk_level²`, pero no eleva `risk_level` al cuadrado ni necesita factorizar `Σ`. Con la forma cuadrática el solver fallaba con valores grandes de `risk_level` (desde `1e6`), y la de norma resuelve igual aunque la covarianza sea singular.

## 3. Unidades de `risk_level`

| Modelo | `risk_level` significa | Ejemplo |
|---|---|---|
| `markowitz` | Volatilidad anualizada máxima, en decimal | `0.15` = 15 % anual |
| `cvar` | CVaR diario máximo al 95 %, en decimal | `0.025` = la pérdida promedio en el peor 5 % de los días no pasa de 2.5 % |

Con `data/returns.csv` y `max_weight = 0.15`:

| Caso | Retorno anual | Volatilidad anual | CVaR diario 95 % |
|---|---|---|---|
| Markowitz, `risk_level = 1.0` (el ejemplo del enunciado) | 24.69 % | 20.00 % | 2.84 % |
| Markowitz, `risk_level = 0.15` | 21.60 % | 15.00 % | 2.10 % |
| CVaR, `risk_level = 0.025` | 23.59 % | 17.72 % | 2.50 % |

- **Con el `1.0` del ejemplo la restricción de riesgo no limita:** pide hasta 100 % de volatilidad anual y el mejor portafolio con tope de 15 % por activo tiene 20 %. El resultado es el portafolio de máximo retorno con tope por activo: SPY 10 %, y FTEC, QQQM, SOXX, VUG, IAUM y XLY 15 % cada uno.
- La volatilidad mínima alcanzable con `max_weight = 0.15` es 9.49 %. Por debajo, la respuesta es 422 `INFEASIBLE_PORTFOLIO`.
- `0.15` sí limita: el portafolio usa exactamente 15.00 % de volatilidad y se diversifica hacia FLIN y BIL.

## 4. Modelo CVaR (Rockafellar-Uryasev)

Se elige con `-F "model=cvar"`. Mide el riesgo en la cola de pérdidas en lugar de la dispersión total, sobre los días históricos como escenarios equiprobables (β = 0.95):

```
maximizar    μ_dᵀw
sujeto a     uₜ ≥ −rₜᵀw − α,  uₜ ≥ 0         para cada día t
             α + Σ uₜ / ((1 − β) T) ≤ risk_level
             Σ wᵢ = 1,  0 ≤ wᵢ ≤ max_weight
```

Es un problema lineal. Con `data/returns.csv` y `max_weight = 0.15`: sin restricción efectiva el CVaR es 2.84 % y coincide con el portafolio de Markowitz sin restricción; el mínimo alcanzable es 1.26 %, y `0.025` sí limita.

## 5. Limitaciones

- **La media muestral es un estimador ruidoso** del retorno esperado, y el optimizador la amplifica: concentra el peso en los activos que más subieron en la muestra.
- **Covarianza muestral sin regularizar.** Con más activos convendría un estimador robusto (por ejemplo Ledoit-Wolf).
- **Solo posiciones largas** y sin costos de transacción.
- **Se optimiza y se evalúa sobre la misma muestra:** las métricas reportadas son dentro de muestra, no una estimación del desempeño futuro.
- **Franja de 500 junto al riesgo mínimo:** en una franja muy estrecha justo por debajo del riesgo mínimo alcanzable (del orden de 0.01 %), Clarabel no logra certificar que el problema es inviable y la respuesta es 500 en lugar de 422.
- **Errores de la plataforma:** los que genera AWS antes de llegar a la aplicación (throttling, timeout de 30 s, cuerpos de más de ~4.5 MB) no llevan el formato de error de la aplicación.
- **Arranque en frío:** la primera petición tras un rato sin uso tarda varios segundos.

## 6. Correrlo en local

Requisitos: Python 3.13 y [uv](https://docs.astral.sh/uv/). Docker para la imagen.

```bash
uv sync
uv run uvicorn portfolio_optimizer.adapters.inbound.http.app:app --port 8080
# abrir http://localhost:8080/  o  scripts/smoke_test.sh http://localhost:8080
```

Con Docker (la misma imagen que corre en Lambda):

```bash
docker build --platform linux/amd64 -t portfolio-optimizer .
docker run --rm -p 8080:8080 portfolio-optimizer
```

Pruebas y barreras de calidad (las mismas que corren en pre-commit y en CI):

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run pre-commit install   # una vez, para correrlas en cada commit
```

`pytest` exige 90 % de cobertura sobre dominio, caso de uso y adaptadores de salida; ruff limita la complejidad ciclomática a 6 por función y mypy corre en modo estricto.

## 7. Despliegue

Lo hace GitHub Actions en cada push a `main` (`.github/workflows/deploy.yml`): corre CI, despliega con CDK usando credenciales temporales por OIDC y ejecuta una prueba de humo contra la URL pública. La configuración inicial es manual y se hace una sola vez, con credenciales de AWS activas y Node.js instalado (la CLI de CDK corre con `npx`):

```bash
# 1. Preparar la cuenta para CDK
npx aws-cdk bootstrap aws://<ACCOUNT_ID>/us-east-1

# 2. ¿La cuenta ya tiene el proveedor OIDC de GitHub?
aws iam list-open-id-connect-providers

# 3. Crear el rol de despliegue. Si el paso 2 mostró el proveedor, agregar -c oidc_provider_arn=<arn>
npx aws-cdk deploy GithubOidcStack

# 4. Guardar la salida DeployRoleArn como variable del repositorio
gh variable set AWS_DEPLOY_ROLE_ARN --body "<DeployRoleArn>"

# 5. Integrar a main: deploy.yml despliega PortfolioOptimizerStack e imprime ServiceUrl
```

El repositorio que puede desplegar se define en `cdk.json` (`github_repo`), y el rol solo confía en la rama `main` de ese repositorio. Si el repositorio usa el subject OIDC inmutable de GitHub (`gh api repos/<owner>/<repo>/actions/oidc/customization/sub` devuelve `use_immutable_subject: true`), `github_repo` va en ese formato (`<owner>@<id>/<repo>@<id>`, el `sub_claim_prefix` sin `repo:`), o GitHub no podrá asumir el rol.

## 8. Diseño del código

Arquitectura hexagonal: el dominio y el caso de uso no importan cvxpy, pandas ni FastAPI. **Agregar un modelo es escribir una clase que cumpla `PortfolioOptimizer` y añadir una línea en `bootstrap.py`**; el caso de uso, el dominio y las rutas no cambian (hay una prueba que lo demuestra).

| Patrón | Archivo | Para qué |
|---|---|---|
| Strategy | `domain/ports.py`, `adapters/outbound/optimizers/markowitz.py`, `cvar.py` | Cambiar el modelo de optimización sin tocar el caso de uso. |
| Adapter | `adapters/outbound/csv_reader.py`, `adapters/outbound/optimizers/`, `adapters/inbound/http/` | Aislar pandas, cvxpy y FastAPI detrás de puertos. |
| Decorator | `adapters/outbound/optimizers/observed.py` | Log estructurado (modelo, tamaño, duración, resultado) para cualquier modelo. |
| Specification | `domain/specifications.py` | Rechazar antes del solver lo imposible: `activos × max_weight < 1` o menos de 30 días. |
| Value Object | `domain/model.py` | `RiskLevel`, `MaxWeight`, `AssetReturns`, `Weights` inmutables y validados al construirse. |
| Caso de uso | `application/optimize_portfolio.py` | Orquestar leer, validar, optimizar y medir. |
| Inyección de dependencias | `bootstrap.py` y `Depends` de FastAPI | Una sola raíz de composición; las pruebas sustituyen piezas sin parches. |

Los errores de negocio son excepciones de dominio con un código estable (`domain/errors.py`), traducidas a HTTP en un solo lugar (`adapters/inbound/http/errors.py`).

La página usa htmx 4.0.2, servido desde `static/`.

## 9. Arquitectura para producción

La propuesta para llevar el servicio a clientes (fases, patrones de resiliencia, observabilidad, seguridad y la evolución a colas y Fargate) está en [`docs/arquitectura-produccion.md`](docs/arquitectura-produccion.md).

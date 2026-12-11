# Arquitectura para producción y justificación del stack

Responde a la Pregunta 2 del enunciado: cómo poner el servicio de optimización de portafolios a disposición de clientes de forma escalable, con qué herramientas y por qué.

## Resumen

El servicio se empaqueta como una imagen de contenedor con un servidor web normal (FastAPI). Esa imagen corre hoy en AWS Lambda detrás de API Gateway y puede correr mañana en Fargate sin cambiar código. La arquitectura crece en tres fases, y solo se pasa a la siguiente cuando una medición lo justifica.

| Fase | Cuándo | Qué cambia |
|---|---|---|
| 1. Síncrona en Lambda | Hoy. Tráfico esporádico, archivos chicos, optimizaciones de segundos. | Nada: es lo desplegado. |
| 2. Asíncrona con cola | Cuando haya archivos de más de 4 MB u optimizaciones de más de 30 s. | Se agregan S3, SQS, workers y una tabla de trabajos. |
| 3. Cómputo sostenido en Fargate | Cuando el tráfico sea constante o el arranque en frío sea inaceptable. | La misma imagen pasa a ECS Fargate detrás de un balanceador. |

## Fase 1: lo que está desplegado

```mermaid
flowchart LR
    C[Cliente o navegador] -->|HTTPS| G[API Gateway HTTP API<br/>throttling]
    G --> L[AWS Lambda<br/>imagen de contenedor<br/>Lambda Web Adapter + FastAPI]
    L --> W[CloudWatch Logs]
    E[Amazon ECR] -.imagen.-> L
    A[GitHub Actions] -->|OIDC| K[AWS CDK]
    K --> E
    K --> G
    K --> L
```

### Componentes y por qué

| Componente | Elección | Por qué | Alternativa descartada |
|---|---|---|---|
| Cómputo | AWS Lambda con imagen de contenedor | El uso es esporádico y cada petición es independiente: se paga por uso y escala a cero. La imagen admite hasta 10 GB, suficiente para numpy, pandas y cvxpy. | Lambda en zip: las dependencias rondan el límite de 250 MB. |
| Puente web | Lambda Web Adapter | El contenedor es un servidor web estándar. La misma imagen corre en local, en Lambda y en Fargate. | Un handler propio de Lambda: ata el código al formato de eventos. |
| Entrada | API Gateway HTTP API | HTTPS, throttling y URL pública con muy poca configuración. | Function URL: más simple, pero sin throttling. |
| Framework | FastAPI | Lee `multipart/form-data` sin código extra, valida tipos y publica documentación OpenAPI en `/docs`. | Flask: habría que agregar validación y documentación a mano. |
| Optimización | cvxpy con Clarabel | La formulación matemática queda explícita y legible, y cvxpy verifica que el problema sea convexo. Cada modelo es una clase intercambiable detrás de una misma interfaz. | PyPortfolioOpt o Riskfolio-Lib: ocultan la formulación, que es justo lo que se quiere mostrar. scipy: no garantiza el óptimo global. |
| Infraestructura | AWS CDK en Python | Mismo lenguaje que el servicio, y construye y publica la imagen como parte del despliegue. | Terraform: muy usado, pero la imagen se construye y publica en un paso aparte. |
| CI/CD | GitHub Actions con OIDC | Vive junto al código y no guarda llaves de AWS de larga duración. | Llaves de acceso como secretos: riesgo innecesario. |
| Frontend | HTMX con plantillas del mismo servicio | Una sola pieza desplegable, sin toolchain de Node ni CORS. | Una SPA: desproporcionada para una página de demostración. |
| Paquetes | uv | Instalación rápida y un lock reproducible en local, CI e imagen. | pip con requirements: sin lock completo. |
| Calidad | ruff, mypy estricto, pytest, pre-commit | Las mismas barreras en la máquina de quien desarrolla y en CI. | |

Una nota honesta sobre CDK: el código de infraestructura es Python, pero la CLI de CDK necesita Node.js. Es un requisito de herramienta, no de código.

### Límites de esta fase

| Límite | Valor | Consecuencia |
|---|---|---|
| Carga por invocación de Lambda | 6 MB | El servicio rechaza archivos de más de 4 MB, porque el cuerpo viaja codificado en base64. |
| Carga de API Gateway HTTP API | 10 MB | No es el límite que aprieta. |
| Timeout de integración de HTTP API | 30 s | El solver se corta a los 20 s y la función a los 29 s. |
| Duración máxima de una función | 15 min | Relevante para la fase 2, no para la 1. |
| Arranque en frío | Varios segundos | La primera petición tras un rato sin uso es lenta. Aceptable para uso esporádico. |

## Patrones de arquitectura

| Patrón | Fase 1 (Lambda) | Fase 3 (Fargate) |
|---|---|---|
| Stateless Service | El CSV llega en la petición y no se guarda nada. | Igual: permite agregar tareas sin coordinación. |
| Bulkhead | Cada instancia de la función atiende una sola optimización, así que una pesada no afecta a otra. El total lo acota hoy el throttling de API Gateway; con clientes reales se agrega concurrencia reservada. | Un tope de optimizaciones simultáneas por tarea. |
| Rate Limiting | Throttling global en API Gateway. | Lo mismo, en la entrada. |
| Backpressure | Al llegar al tope, la petición se rechaza de inmediato en lugar de encolarse. | El tope por tarea responde `429` cuando no hay capacidad. |
| Health Check | `GET /health`, que Lambda Web Adapter consulta antes de aceptar tráfico. | La misma ruta, consultada por el balanceador. |
| Fail Fast | Reglas de negocio revisadas antes de llamar al solver: datos suficientes y `activos × peso máximo ≥ 1`. | Igual. |
| Timeout | Límite de tiempo en el solver, por debajo del de la función. | Igual. |
| Queue-Based Load Leveling y Competing Consumers | No aplica. | Es la fase 2. |

Dos precisiones para producción:

- **Rate limiting por cliente.** HTTP API no tiene API keys ni límites por cliente; solo un límite global. Para dar a cada cliente su cuota hay que usar API Gateway REST API con API keys y planes de uso.
- **Concurrencia reservada.** AWS exige dejar 100 unidades de concurrencia sin reservar en la cuenta, así que el valor se define según la cuota de la cuenta.

## Fase 2: trabajos asíncronos

Se adopta cuando un universo grande de activos haga que el archivo o el tiempo de cómputo no quepan en una petición síncrona.

```mermaid
flowchart LR
    C[Cliente] -->|1. pide URL de subida| API[API]
    C -->|2. sube CSV| S3[(S3)]
    C -->|3. crea trabajo| API
    API --> Q[SQS]
    API --> D[(DynamoDB<br/>estado del trabajo)]
    Q --> WK[Workers]
    WK --> S3
    WK --> D
    Q -.fallidos.-> DLQ[Cola de mensajes fallidos]
    C -->|4. consulta estado y resultado| API
```

- El cliente sube el archivo directo a S3 con una URL prefirmada, lo que elimina el límite de 6 MB.
- La API responde `202` con un identificador de trabajo y el cliente consulta el estado.
- **Queue-Based Load Leveling**: la cola absorbe los picos y los workers procesan a su ritmo.
- **Competing Consumers**: varios workers leen de la misma cola; agregar capacidad es agregar workers.
- Los mensajes que fallan varias veces van a una cola aparte para revisarlos.
- El caso de uso y los modelos no cambian: el worker es otro adaptador de entrada sobre el mismo núcleo.

## Fase 3: Fargate

Se adopta cuando el tráfico sea lo bastante constante para que un costo fijo salga más barato que pagar por invocación, o cuando el arranque en frío deje de ser aceptable.

- La misma imagen corre en ECS Fargate detrás de un Application Load Balancer, con autoescalado por CPU.
- No hay cambios de código: Lambda Web Adapter solo actúa dentro de Lambda.
- Se descarta Kubernetes: para un servicio sin estado, su costo de operación no se compensa.

## Observabilidad

| Señal | Cómo |
|---|---|
| Logs | Una línea JSON por optimización (modelo, número de activos, duración, resultado) en CloudWatch Logs. |
| Métricas de plataforma | Invocaciones, errores, duración y rechazos por throttling, que Lambda y API Gateway ya publican. |
| Métricas de negocio | Tiempo de resolución por modelo y cantidad de problemas inviables, derivadas de los logs. |
| Alarmas | Tasa de errores, duración en el percentil 95 cercana al timeout y rechazos sostenidos, con aviso por SNS. |
| Trazas | AWS X-Ray, cuando en la fase 2 haya más de un componente por petición. |

## Seguridad

- Solo HTTPS. La función no tiene más permisos que escribir sus logs.
- Entrada validada y con tope de tamaño antes de procesar.
- Dependencias fijadas en un lock y escaneo de la imagen en ECR.
- Despliegue con credenciales temporales por OIDC, limitadas a la rama `main`.
- En producción con clientes: autenticación con API keys y planes de uso, o con un autorizador JWT, y un firewall de aplicaciones (AWS WAF) delante de la API.

## CI/CD

1. En cada pull request: lint, formato, tipos, pruebas con cobertura, construcción de la imagen y `cdk synth`.
2. Al integrar en `main`: despliegue con CDK y una prueba de humo contra la URL pública con el CSV de ejemplo.
3. Con más de un entorno: un stack por entorno (`staging`, `prod`), promoción con aprobación manual, y despliegue gradual con alias de Lambda para poder revertir.

## Frontend

La página de demostración se sirve desde el mismo servicio con HTMX: sube el CSV y muestra pesos y métricas. Para un producto con clientes, el paso natural es una aplicación estática en S3 con CloudFront que consuma la misma API.

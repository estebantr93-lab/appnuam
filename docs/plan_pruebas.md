# Plan y protocolo de pruebas

Mantenedor de calificaciones tributarias nuam · Unidad 3 · Criterios 3.1.5 y 3.1.6.

## 1. Objetivo y alcance

Verificar que la solución cumple las historias de usuario del HDU y los requisitos de seguridad del
informe (sección 2.5), con los valores del diseño como resultado esperado: el ejemplo del HDU, las
reglas de negocio 1 a 10 y `docs/datos/resultados_esperados.md`.

| Dentro del alcance | Fuera del alcance |
|---|---|
| HU-01, HU-02, HU-03, HU-04, HU-05, HU-06, HU-09, HU-12, HU-13 y HU-14 | Integración real con la Bolsa (se usa el simulador) |
| Base de datos: restricciones, RLS y permisos por rol (P1 a P14) | Despliegue productivo en la nube |
| Seguridad: acceso, sesión, inyección, cabeceras | Pruebas de penetración externas |
| Borde y estrés de la carga masiva y de la grilla | Navegadores antiguos (sin soporte de ES2020) |

## 2. Tipos de prueba

| Tipo | Qué verifica | Dónde | Cantidad |
|---|---|---|---|
| Unitarias | Cálculo, servicio del log, validación por fila, filtros de formato | `*/tests/` | 70 |
| Integración (punta a punta) | Flujos completos con sesión, base y RLS reales: casos de las clases 11 y 12 | `tests_integracion/test_flujos.py` | 19 (incluye las 6 de seguridad) |
| Borde | Límites exactos de cada regla (10.000/10.001, suma 1/1,00000001, 200/201, 5.000/5.001 filas, 10 MB) | `tests_integracion/test_borde_estres.py` | 7 |
| Estrés | Volumen máximo: 5.000 filas validadas y grabadas; grilla con 5.007 calificaciones | `tests_integracion/test_borde_estres.py` | 1 |
| Seguridad | Acceso ajeno, bloqueo, inyección/fórmulas en CSV, cabeceras, cookies, error 500 sin trazas (PS-01 a PS-05, LT-01) | `tests_integracion/test_flujos.py` | (6, contadas arriba) |
| Esquema de base de datos | Restricciones, RLS y permisos directamente en SQL (P1 a P14) | `db/nuam_pruebas_bd.sql` | 14 |
| Manuales y de usabilidad | Recorrido completo en navegador y celular con usuarios del equipo | Sección 6 de este plan | 12 + PU-01 |

## 3. Entorno de prueba

| Elemento | Valor |
|---|---|
| Sistema | Python 3.12 (también 3.13), Django 5.2.8, PostgreSQL 16 |
| Base de pruebas | `test_nuam`, creada por el runner con el usuario dueño; las pruebas corren con `app_mantenedor` (RLS activo) |
| Datos | `cargar_datos_prueba`: 2 corredores, 5 usuarios por rol, 10 instrumentos, 7 calificaciones de la Bolsa |
| Aislamiento | Cada prueba corre en su transacción y se revierte; los CSV subidos van a una carpeta temporal |
| Integración continua | GitHub Actions (`.github/workflows/pruebas.yml`) en cada push y pull request |

## 4. Protocolo de ejecución

1. Preparar el entorno según el README (pasos 1 a 7).
2. Ejecutar las pruebas automáticas y guardar la salida como evidencia:
   ```bash
   python manage.py test --verbosity 2 > evidencia_pruebas.txt 2>&1
   ```
3. Ejecutar las pruebas del esquema sobre una base vacía (README, sección 6) y guardar la salida.
4. Ejecutar el recorrido manual (sección 6) en computador y en celular, anotando el resultado.
5. Registrar en `docs/matriz_pruebas.md`: resultado obtenido, fecha y responsable.
6. Toda diferencia entre lo esperado y lo obtenido se registra en `docs/analisis_resultados.md` con
   su causa, la corrección y una prueba que evite que se repita.
7. Repetir los pasos 2 a 5 después de cada corrección (pruebas de regresión).

### Criterios de entrada y salida

- **Entrada:** el código compila (`python manage.py check` sin errores) y la base se crea con `migrate`.
- **Salida (aprobado):** 100 % de las pruebas automáticas y P1 a P14 con el resultado esperado;
  recorrido manual sin defectos bloqueantes; métricas de la sección 5 cumplidas.

## 5. Métricas

| Métrica | Meta | Resultado (27-11-2026) |
|---|---|---|
| Pruebas automáticas aprobadas | 100 % | 97 de 97 (100 %) |
| Pruebas del esquema con el resultado esperado | 14 de 14 | 14 de 14 |
| Filas de los CSV de prueba que coinciden con `resultados_esperados.md` | 100 % | 29 de 29 (100 %) |
| Historias de usuario con al menos una prueba automática | 100 % | 10 de 10 (ver sección 7) |
| Validar y grabar una carga de 5.000 filas | < 30 s | ≈ 15 s (1,2 s validar + 13,9 s grabar) |
| Mostrar una página de la grilla con 5.007 calificaciones | < 2 s | 0,14 s |
| Errores 500 con traza visible para el usuario | 0 | 0 |

## 6. Pruebas manuales

### Recorrido funcional (computador y celular)

El recorrido de 12 pasos del README («Recorrido de prueba») se ejecuta con cada rol. Formato de registro:

| # | Fecha | Dispositivo y navegador | Responsable | Resultado (Pasa / Falla) | Observación |
|---|---|---|---|---|---|
| 1 a 12 | | | | | |

### PU-01 · Prueba de usabilidad con usuarios

Tres personas que no programaron la aplicación ejecutan, sin ayuda, estas tareas:

| Tarea | Meta |
|---|---|
| Ingresar el ejemplo del HDU | Menos de 3 minutos, sin errores bloqueantes |
| Encontrar por qué una carga masiva no se puede grabar | Identifica la fila y el motivo |
| Modificar una calificación de la Bolsa y explicar qué pasó con la original | Entiende que se creó una copia |

Se registra el tiempo, los errores y los comentarios, y se agrega una fila PU-01 en la matriz.

## 7. Trazabilidad: historia de usuario → pruebas

| HU | Descripción | Pruebas |
|---|---|---|
| HU-01 | Login | `core/tests` (login), C11 a C12 (todas inician sesión) |
| HU-02 | Mantenedor con filtros | `calificaciones/tests/test_ingreso.py::MantenedorTests`, ES-01 |
| HU-03 | Ingreso en 3 pasos con cálculo | C11-1 a C11-4, BO-01 a BO-03, `test_calculo.py` |
| HU-04 | Log de auditoría | `auditoria/tests`, C12-1, C12-3, C12-6 |
| HU-05 | Modificar sin alterar la Bolsa | C12-1, C12-2, PF-04 |
| HU-06 | Carga masiva | C12-4, C12-5, BO-04 a BO-07, ES-01, PS-02, `carga_masiva/tests` |
| HU-09 | Eliminar con confirmación | C12-3, PF-05 |
| HU-12 | Pruebas automáticas | Toda la suite y el CI |
| HU-13 | Aislamiento y gestión de usuarios | C11-5, PS-01, P7, P10, P13, `test_consulta_log.py` |
| HU-14 | Bloqueo al quinto intento | PS-03, `core/tests` |

## 8. Responsables

| Integrante | Rol | Responsabilidad en las pruebas |
|---|---|---|
| Esteban Torres | Front End y QA | Coordina el plan, ejecuta el recorrido manual y PU-01, mantiene la matriz |
| Christian Barrera | Back End | Pruebas de cálculo, ingreso, modificación y carga masiva |
| Tamara Berrios | Product Owner | Aceptación contra los criterios Dado/Cuando/Entonces del HDU; log y usuarios |
| Diego Monsalve | Scrum Master y plataforma | Pruebas del esquema, seguridad, instalación y CI |

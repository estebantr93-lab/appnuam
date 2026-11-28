# Cómo trabajamos en equipo

## Roles y áreas del código

| Integrante | Rol Scrum | Área del código (dueño de las revisiones) |
|---|---|---|
| Tamara Berrios | Product Owner | `auditoria/`, aceptación de las historias contra el HDU |
| Diego Monsalve | Scrum Master y plataforma | `core/`, `integracion_bolsa/`, `db/`, Docker, CI |
| Christian Barrera | Back End | `calificaciones/`, `carga_masiva/` |
| Esteban Torres | Front End y QA | `templates/`, `static/`, `tests_integracion/`, `docs/matriz_pruebas.md` |

Si un cambio toca el área de otro integrante, esa persona revisa el pull request.

## Ramas

- `main`: lo que se demuestra. Solo recibe cambios desde `dev`.
- `dev`: integración.
- `feature/HU-xx-descripcion`: una rama por tarea, creada desde `dev`.

```bash
git checkout dev
git pull
git checkout -b feature/HU-05-modificar-bolsa
```

## Commits

Pequeños y en español, con la historia de usuario al inicio:

```
HU-03: valida que la suma de factores 8 a 19 no supere 1
```

## Pull requests

1. Antes de abrir el pull request: `python manage.py test` en verde.
2. Pull request hacia `dev`, completando la plantilla.
3. Lo revisa y aprueba otro integrante (el dueño del área, si corresponde).
4. El CI de GitHub Actions debe terminar en verde.
5. Se fusiona en `dev`; `dev` se fusiona en `main` antes de cada demostración.

## Definición de terminado

- La historia cumple sus criterios Dado/Cuando/Entonces del HDU (lo valida Tamara).
- Tiene pruebas automáticas y todas pasan.
- La pantalla sigue el prototipo y funciona en ancho de celular.
- Si cambió la instalación o un comando, el README está actualizado.
- Si se encontró una diferencia entre lo esperado y lo obtenido, quedó en `docs/analisis_resultados.md`.

## Reglas que no se negocian

- `db/nuam_esquema_bd.sql` es la fuente de verdad: no se cambia sin acuerdo de Diego y Tamara.
- Nunca se suben credenciales ni el archivo `.env`.
- `calificaciones/calculo.py` es la única función de cálculo; no se copia.
- Las firmas de `calcular_factores`, `registrar` y `rol_requerido` no se cambian sin avisar al equipo.

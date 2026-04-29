# forja-console

Master console TUI para proyectos forja.

```bash
pip install forja forja-console
forja-console
```

## Qué muestra

- Todos los proyectos forja en el directorio actual
- Pipelines, sources y migraciones por proyecto
- Plugins instalados del ecosistema forja
- Log en tiempo real de ejecuciones

## Atajos

| Tecla | Acción |
|---|---|
| `R` | Run — ejecutar pipeline |
| `D` | Doctor — diagnosticar proyecto |
| `M` | Migrate — ver migraciones pendientes |
| `⇧R` | Refresh — recargar proyectos |
| `Q` | Salir |

## Opciones

```bash
forja-console                    # busca en el directorio actual
forja-console --path ~/proyectos # busca en un directorio específico
```

## Licencia

MIT

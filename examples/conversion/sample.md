---
title: Guía rápida de despliegue
author: Equipo de Plataforma
date: 12 de marzo de 2026
---

# Introducción

Este documento explica cómo **desplegar** el servicio en *producción* usando `docker compose`.
Consulta la [documentación oficial](https://docs.docker.com/compose/) y el ticket #42 con 50 % de avance.

> [!NOTE]
> El despliegue tarda unos **5 minutos**.

> [!WARNING]
> No ejecutes las migraciones dos veces.

## Requisitos

1. Docker 24 o superior
2. Acceso al registro privado
   - Usuario con rol `deployer`
   - Token válido
3. Variables de entorno configuradas

- [x] Revisar la configuración
- [ ] Avisar al equipo

## Pasos

```bash
docker compose pull
docker compose up -d
```

```console
$ docker ps
CONTAINER ID   IMAGE
```

```python
def salud(url):
    return requests.get(url).status_code == 200
```

La latencia media es $\mu = \frac{1}{n}\sum_i t_i$ y el objetivo es:

$$
\mu < 200\ \text{ms}
$$

| Entorno | Réplicas | Memoria |
|---|:---:|---:|
| Pruebas | 1 | 512 MB |
| Producción | 3 | 2 GB |

Texto con nota al pie[^1] y ~~tachado~~.

[^1]: Medido en marzo de 2026.

::: idea
Automatiza este proceso con un *pipeline* de CI.
:::

![Esquema del despliegue](logo.png)

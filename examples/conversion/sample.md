---
title: Deployment quick guide
author: Platform Team
date: 12 March 2026
---

# Introduction

This document explains how to **deploy** the service to *production* with `docker compose`.
See the [official documentation](https://docs.docker.com/compose/) and ticket #42, 50 % done.

> [!NOTE]
> The deployment takes about **5 minutes**.

> [!WARNING]
> Do not run the migrations twice.

## Requirements

1. Docker 24 or later
2. Access to the private registry
   - User with the `deployer` role
   - Valid token
3. Environment variables set

- [x] Review the configuration
- [ ] Tell the team

## Steps

```bash
docker compose pull
docker compose up -d
```

```console
$ docker ps
CONTAINER ID   IMAGE
```

```python
def health(url):
    return requests.get(url).status_code == 200
```

The mean latency is $\mu = \frac{1}{n}\sum_i t_i$ and the target is:

$$
\mu < 200\ \text{ms}
$$

| Environment | Replicas | Memory |
|---|:---:|---:|
| Testing | 1 | 512 MB |
| Production | 3 | 2 GB |

Text with a footnote[^1] and ~~strikethrough~~.

[^1]: Measured in March 2026.

::: idea
Automate this process with a CI *pipeline*.
:::

![Deployment diagram](logo.png)

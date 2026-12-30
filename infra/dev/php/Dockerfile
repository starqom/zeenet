FROM composer:2.11.4@sha256:e9b7acaf51666397cca0df2e570b7e1bf01a3bb8154737244025b6e215baaa0e AS composer

FROM php:8.4.29-fpm-alpine3.25@sha256:d17ceb771c11fd5d5afa8c5a520224a0dc21fa9ed86800e5d7d0b5dd53305a8f AS runtime

# Alpine v3.25 package versions observed on 2026-12-30; see infra/dev/versions.lock.json.
RUN apk add --no-cache libpq=19.0-r1 \
    && apk add --no-cache --virtual .build-deps libpq-dev=19.0-r1 \
    && docker-php-ext-install -j"$(nproc)" pdo_pgsql \
    && apk del .build-deps

COPY --from=composer /usr/bin/composer /usr/local/bin/composer
RUN chmod 0755 /usr/local/bin/composer

ENV COMPOSER_ALLOW_SUPERUSER=1
WORKDIR /app

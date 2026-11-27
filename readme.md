# URL Shortener

A Django REST API project that turns long URLs into short, shareable links. Users can register, log in, create short links with generated or custom aliases, and view their saved links. Each short link redirects visitors to the original URL.

The project also provides visit analytics, including total visits, unique visitors, device types, and browsers. Celery handles background tasks, while Redis provides caching.

## Table of contents

- [Requirements](#requirements)
- [Getting started](#getting-started)

## Requirements

* [Python3](https://www.python.org/)
* [Django](https://www.djangoproject.com/)
* [Django Rest Framework](https://www.django-rest-framework.org/)
* [Redis](https://redis.io/)
* [Celery](http://www.celeryproject.org/)

## Project Overview

The project is a [Django](https://www.djangoproject.com/start/) application. It serves a URL Shortener using DRF. 

## Getting started

#### Clone the repository

```bash
git clone https://github.com/Arshiya2801/url-shortener.git
```

#### Prepare the project
```bash
cd url-shortener
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### Run celery worker

```bash
celery -A UrlShortener worker -B -l info
```

#### Run project

```bash
./manage.py runserver 8000
```

After running the project, it will be accessed through port 8000

#### Happy coding!

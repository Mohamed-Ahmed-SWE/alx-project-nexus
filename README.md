# Nexus Store

An online store built with Django and PostgreSQL. It has a shop, a cart, checkout, a staff dashboard and a REST API. Built as the capstone project for the ALX ProDev Backend Engineering program.

![Shop page](docs/screenshots/shop.png)

## Demo video

<!-- PUT THE VIDEO LINK HERE -->

[Download the video](docs/nexus-demo.mp4) (68 seconds, with voice and captions)

## Project documents

These were made for the first version, in September 2025.

- [Presentation slides](https://docs.google.com/presentation/d/1z4o_UOKDW_0jvJ6VSJtcUD_MOooUVFktt2YEX7ZhhqU/edit?usp=sharing)
- [Database diagram (ERD)](https://drive.google.com/file/d/1Ia26xv9PQZlnbwLdQ-9RcaB1qN6G5w8g/view?usp=sharing)
- [First demo video](https://mega.nz/file/p64XRJhT#7ZV-G7edxcpZYuJ1OVy4Nr3ilqS4UqqEOHHUrC_fEuM), which shows the old design

## Features

**Customers**
- Sign up, log in and edit their profile
- Browse products with search, category, price and sorting filters
- Manage a cart, limited to the stock that is really available
- Check out: the order is created and the stock is reduced in one step
- See their own orders and their status
- Reset a forgotten password by email
- Switch between light and dark mode

**Staff**
- Manage products, categories, orders and users
- See sales charts and recent orders
- Change the status of an order
- Export orders to CSV

**API**
- JWT login and token refresh
- Filtering, search, ordering and pagination
- Swagger and ReDoc documentation

## Tech stack

| Area | Tools |
|---|---|
| Backend | Python 3.12, Django 5.2, Django REST Framework |
| Authentication | Simple JWT for the API, Django sessions for the website |
| Database | SQLite by default, PostgreSQL through `DATABASE_URL` |
| API documentation | drf-yasg (Swagger and ReDoc) |
| Frontend | Django templates, Bootstrap 5, Chart.js |
| Running it | Docker Compose, Gunicorn, WhiteNoise |
| Checks | GitHub Actions runs all tests on PostgreSQL |

## How it works

```mermaid
flowchart LR
    B[Browser] --> D[dashboard: web pages]
    A[API client] --> R[REST API with JWT]
    D --> S[Shared rules: cart, stock, checkout]
    R --> S
    S --> P[(PostgreSQL)]
```

The website and the API use the same functions for the cart and checkout, so both follow the same rules.

| App | What it does |
|---|---|
| `users` | Accounts and the login limit |
| `products` | Products, categories and sample data |
| `carts` | Cart rules (`carts/services.py`) |
| `orders` | Orders, checkout (`orders/services.py`) and sales reports |
| `dashboard` | All the web pages |

## Run it

### With Docker

You need only Docker.

```bash
git clone https://github.com/Mohamed-Ahmed-SWE/alx-project-nexus.git
cd alx-project-nexus
docker compose up --build -d
docker compose exec web python manage.py seed_demo
```

Open http://localhost:8010. The last command adds sample products, users and orders, and prints the password for `demo_admin` and `demo_customer`.

### Without Docker

You need Python 3.12. This way uses SQLite.

```bash
python -m venv venv
```

Activate it with `venv\Scripts\activate` on Windows, or `source venv/bin/activate` on Linux and macOS. Copy `.env.example` to `.env`, then run:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000. To start with an empty store, use `createsuperuser` in place of `seed_demo`.

### Settings

| Name | Meaning |
|---|---|
| `SECRET_KEY` | Required when `DEBUG` is not `True` |
| `DEBUG` | `True` only on your own computer |
| `DATABASE_URL` | Leave it empty for SQLite |
| `ALLOWED_HOSTS` | Host names, separated by commas |
| `CSRF_TRUSTED_ORIGINS` | Full site addresses, such as `https://shop.example.com` |
| `HTTPS_ONLY` | On by default when `DEBUG` is off |
| `SHIPPING_COST` | Shipping price for each order, 5.00 by default |
| `EMAIL_HOST` | Mail server for password resets. Without it, emails are printed in the terminal |

## Main API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/users/signup/` | Create an account |
| POST | `/api/auth/login/` | Get JWT tokens |
| POST | `/api/auth/refresh/` | Refresh the access token |
| GET | `/api/products/products/` | List products |
| GET | `/api/products/categories/` | List categories |
| GET | `/api/carts/cart/` | View your cart |
| POST | `/api/carts/cart/add/` | Add a product |
| POST | `/api/orders/checkout/` | Turn the cart into an order |
| GET | `/api/orders/orders/` | List your orders |

Full documentation is at `/api/docs/` while the server is running.

## Tests

```bash
python manage.py test
```

The 56 tests cover permissions, stock limits, checkout, the login limit, password reset, sample data and the number of database queries.

## Security

- Customers can open only their own orders. Only staff can change an order.
- Prices always come from the database, never from the request.
- Checkout locks the cart and the products, so a double click cannot create two orders and the last item is not sold twice.
- Five wrong passwords block that username from that address for five minutes, on the website, the API and the admin site.
- Staff cannot change or delete a superuser.
- A product in a past order cannot be deleted, so the order history stays correct.

## Screenshots

| Cart | Staff dashboard |
|---|---|
| ![Cart](docs/screenshots/cart.png) | ![Dashboard](docs/screenshots/dashboard.png) |

| Shop in dark mode | Orders |
|---|---|
| ![Shop in dark mode](docs/screenshots/shop-dark.png) | ![Orders](docs/screenshots/orders.png) |

The product pictures are drawings made for this project.

## Challenges and what I learned

- **Database design:** I drew an ERD in Draw.io first, to plan the relationships between users, carts, products and orders.
- **Login security:** I added JWT authentication with Django REST Framework.
- **Large lists:** I added filters and pagination to the API endpoints.
- **API documentation:** I used Swagger, so frontend developers can see and try every endpoint.

I became more confident in designing backend systems, and I learned how much teamwork and documentation matter in real projects.

I worked with ProDev backend and frontend learners on Discord to match the API with what the frontend needed.

## Known limits

- There is no online payment. Checkout creates a pending order.
- Cancelling an order does not return its items to the stock.
- The login limit is counted in each server process. Several servers need a shared cache, such as Redis.
- Product photos are saved on the server's disk. A host that clears its disk needs file storage.

## Future improvements

- Background tasks with Celery and RabbitMQ, such as order processing
- Redis caching

## Author

Mohamed Ahmed, Computer Science student. [GitHub](https://github.com/Mohamed-Ahmed-SWE)

## License

[MIT](LICENSE)

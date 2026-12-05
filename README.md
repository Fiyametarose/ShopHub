# ShopHub

ShopHub is a Django-based, server-rendered e-commerce demo with buyer and seller
accounts. It is suitable for study and local evaluation, not for handling real
customers, inventory, or payments.

## What is implemented

- Product catalogue, category filtering, search, product pages, and image uploads.
- Buyer registration/login, cart, checkout/address forms, order history, coupons,
  and refund requests.
- Seller onboarding, product/stock management, seller order views, and order
  status controls.
- Stripe payment code, Django admin, sample data commands, and both pytest and
  Behave-style test sources.

## Stack and data

- Python 3.11 is the tested target. The dependencies were upgraded from the
  Django 2.2-era pins to Django 5.2 and compatible Django packages.
- Django templates, Django Allauth, django-countries, django-crispy-forms,
  Pillow, Stripe's Python SDK, pytest, behave-django, and WhiteNoise. The
  optional Linux deployment uses Gunicorn.
- Development uses SQLite (`db.sqlite3`) and committed Django migrations.
  Production settings require a PostgreSQL `DATABASE_URL`, configured secrets,
  allowed hosts, and HTTPS; they do not provision a database or deploy the app.
- No third-party product photos are included. Product cards use a clearly
  labeled, project-generated SVG placeholder when an item has no uploaded image.
  User-uploaded media is local runtime data and excluded from version control.

## Local setup

Use Python 3.11 and a virtual environment. Legacy setup/fix guides and shell
scripts are excluded from this publication: they are unverified, and some can
overwrite source templates, delete a local database, or install packages into
system Python. Follow this README instead.

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On macOS/Linux, use `python3.11 -m venv .venv`, activate with
`source .venv/bin/activate`, and copy `.env.example` to `.env`.

Generate a fresh local Django secret and put it in `.env` as `SECRET_KEY`:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set `STRIPE_TEST_PUBLIC_KEY` and `STRIPE_TEST_SECRET_KEY` to Stripe **test**
credentials if exercising payment flows. Never put live keys in this project or
commit `.env`. Placeholder values allow local non-payment pages to load but do
not make payment calls functional.

## Migrate and run

The default `manage.py` settings are for local development:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Optional sample data commands are
`python manage.py populate_dummy_data` and
`python manage.py populate_vendor_data`; inspect their source before running.
They create synthetic demo users/products and local placeholder images. Seeded
accounts have unusable passwords; create your own account to test login flows.
Use only a disposable local database.

## Tests

`pytest.ini` selects the test settings, which use in-memory SQLite. With the
virtual environment active and a non-empty `SECRET_KEY` available through
`.env` or the environment:

```powershell
python -m pytest -q
```

The repository also contains Behave feature files, but their invocation and
coverage are not established by the current pytest workflow.

The release-review suite is `core/tests/test_release_workflows.py`. It covers
buyer cart updates, CSRF enforcement, inactive-product protection, seller
ownership/stock controls, and invalid refund-form handling. The GitHub Actions
workflow at `.github/workflows/ci.yml` runs Django checks and the test suite; it
uses no secrets and has no deployment steps.

## Optional free catalog preview

`render.yaml` describes an optional Render free web service using the dedicated
`djecommerce.settings.demo` profile. The public profile exposes only GET-based
catalog browsing and product pages. Accounts, administration, cart changes,
seller actions, address forms, checkout, and payment routes are blocked; Stripe
keys are empty and the demo never calls a payment provider. Seeded products are
fictional, and the seeder omits generated media in this mode.

The demo uses SQLite at `/tmp/shophub-demo.sqlite3` with no persistent disk.
Render's free service may spin down and its local filesystem is ephemeral, so
the database can reset; it is not suitable for user accounts or retained data.
The blueprint is not a live deployment, and no demo URL is published. A Render
account is required to create the service. The normal local settings and full
buyer/seller workflows remain unchanged.

## Screenshots

These screenshots were captured from the local application using synthetic
catalog data and generated placeholder imagery. They are not a live service or
evidence of real transactions.

![ShopHub home page](docs/screenshots/shophub-home.png)

![ShopHub product page](docs/screenshots/shophub-product.png)

## Limitations and security notes

- Development settings set `DEBUG=True`. Production settings require
  environment-provided configuration and prohibit live Stripe keys. There is
  no hosted database, persistent media service, deployment secret, or live
  deployment configured. Do not expose development settings to the internet.
- The payment integration uses the legacy Stripe Charges API, has no
  idempotency protection, and updates order/stock records after charging without
  an atomic transaction or concurrency-safe stock reservation. Do not process
  real payments.
- PayPal is offered as a checkout choice but no PayPal integration is present.
  Refund requests are recorded for manual review; seller approval does not
  issue a payment-provider refund.
- Cart mutations and seller product activation use POST requests with CSRF
  protection. Refund requests require an authenticated buyer and a completed
  order owned by that buyer; seller refund actions are scoped to that seller's
  products.
- Account, address, order, refund, and payment-reference data are stored by the
  app. Protect the database and uploaded media; no privacy/retention policy or
  production data-handling controls are supplied. Signup email verification is
  disabled in base settings.
- Sample catalog data is synthetic. Seeded users have unusable passwords; run
  data commands only against a disposable local database.

## Licensing and bundled assets

The supplied source archive includes a README identifying
[JustDjango's django-ecommerce project](https://github.com/justdjango/django-ecommerce)
as the upstream basis, and includes its GPL-3.0 license text. The license and
upstream attribution are retained in this review copy. The archive does not
identify individual coursework contributors, so no additional authorship
claims are made. MDBootstrap assets were removed because redistribution rights
were not established. Unverified product JPEGs were removed and replaced in
the interface by the project-generated placeholder SVG. Active bundled
Bootstrap, jQuery, and Popper notices are recorded in
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Review cleanup

The supplied `.env`, SQLite database, coverage output, pytest cache, and Python
bytecode were excluded as secrets or generated artifacts. Unverified product
images and inactive vendor assets were removed from this review copy. Existing
application functionality was preserved while unsafe cart and seller toggles
were changed to CSRF-protected POST actions.

## Development provenance

This repository was initialized from the reviewed source at original commit `a382212aaa89a3b14dcb363a5551106a91e4f300`. The original history records GitHub Copilot assistance. Dataset attribution, licensing, and evaluation limitations are preserved.

"""Short original UI copy. Lengths are capped so only the injected clip overflows."""

from __future__ import annotations

import random

COMPANIES = ("Northwind", "Harbor", "Kindred", "Sable", "Lumen", "Oakline", "Paper", "Bright")
PEOPLE = ("Maya Chen", "Luis Ortega", "Priya Shah", "Jonah Adler", "Elena Voss", "Samir Iqbal")
HEADLINES = (
    "Straightforward pricing",
    "Pricing that stays quiet",
    "One price for the team",
    "Plans without surprises",
)
LEDES = (
    "Pick a plan now. Change it any time.",
    "Every plan includes the core workspace.",
    "Start small and add seats later.",
    "No setup fee. Cancel when you want.",
)
FEATURES = (
    "3 projects",
    "Email support",
    "Shared notes",
    "Export CSV",
    "2 editors",
    "Audit log",
    "Custom domain",
    "Priority chat",
    "Status page",
    "File uploads",
)
PLAN_NAMES = ("Starter", "Studio", "Team")
PRICES = (12, 18, 24, 29, 36, 48, 64)
STAT_VALUES = {
    "Revenue": ("$6,240", "$8,420", "$12,080"),
    "Orders": ("128", "312", "640"),
    "Refunds": ("4", "6", "11"),
    "Visits": ("920", "1,204", "3,880"),
}
ROW_TITLES = ("Invoice paid", "New signup", "Refund sent", "Domain added")
ROW_META = ("Today", "Yesterday", "Monday", "Last week")
ROW_AMOUNTS = ("+$240", "+$64", "+$12", "-$18")


def _email(person: str, company: str) -> str:
    first = person.split()[0].lower()
    return f"{first}@{company.lower()}.io"


def _long_email(person: str, company: str) -> str:
    local = person.lower().replace(" ", ".")
    return f"{local}.operations.desk@{company.lower()}.io"


def pricing_copy(rng: random.Random) -> dict:
    prices = sorted(rng.sample(PRICES, 3))
    features = rng.sample(FEATURES, 6)
    plans = []
    for index, name in enumerate(PLAN_NAMES):
        plans.append(
            {
                "name": name,
                "price": f"${prices[index]}",
                "features": features[index * 2 : index * 2 + 2],
            }
        )
    company = rng.choice(COMPANIES)
    return {
        "company": company,
        "title": rng.choice(HEADLINES),
        "lede": rng.choice(LEDES),
        "nav": ["Plans", "Stories"],
        "signin": "Sign in",
        "plans": plans,
        "overflow_plan": "Professional workspace",
    }


def dashboard_copy(rng: random.Random) -> dict:
    stats = []
    for label, choices in STAT_VALUES.items():
        stats.append({"label": label, "value": rng.choice(choices)})
    rows = []
    metas = rng.sample(ROW_META, len(ROW_TITLES))
    amounts = rng.sample(ROW_AMOUNTS, len(ROW_TITLES))
    for index, title in enumerate(ROW_TITLES):
        rows.append({"title": title, "meta": metas[index], "amount": amounts[index]})
    return {
        "product": rng.choice(COMPANIES),
        "person": rng.choice(PEOPLE),
        "nav": ["Home", "Pay", "Card", "More"],
        "stats": stats,
        "rows": rows,
        "overflow_row": "International transfer",
    }


def login_copy(rng: random.Random) -> dict:
    return {
        "product": rng.choice(COMPANIES),
        "title": "Welcome back",
        "lede": "Use your work email to continue.",
        "email_label": "Email",
        "password_label": "Password",
        "email_ph": "Email",
        "password_ph": "Password",
        "submit": "Sign in",
        "forgot": "Forgot password",
        "overflow_lede": "Use your work email to continue today please",
    }


def settings_copy(rng: random.Random, mode: str) -> dict:
    person = rng.choice(PEOPLE)
    company = rng.choice(COMPANIES)
    theme = "Dark" if mode == "dark" else "Light"
    return {
        "title": "Settings",
        "overflow_email": _long_email(person, company),
        "groups": [
            {
                "heading": "Account",
                "rows": [
                    {"label": "Name", "value": person},
                    {"label": "Email", "value": _email(person, company)},
                    {"label": "Plan", "value": rng.choice(("Annual", "Monthly"))},
                ],
            },
            {
                "heading": "Preferences",
                "rows": [
                    {"label": "Theme", "value": theme},
                    {"label": "Text size", "value": rng.choice(("Large", "Medium"))},
                    {"label": "Digest", "value": rng.choice(("Weekly", "Daily"))},
                ],
            },
        ],
    }

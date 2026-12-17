"""
Weather & News Agent
- Fetches live weather for Coimbatore (Open-Meteo; no API key).
- Fetches the top 2 international and top 2 Indian news stories from Google News RSS.
- Sends one HTML email using Gmail SMTP.
- Run directly with: python main.py
- Gmail sender, app password, and recipient are configured below.
"""

import html
import re
import smtplib
import ssl
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.message import EmailMessage
from email.utils import format_datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
import os

load_dotenv()

SENDER_EMAIL = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL")
# ---------------------------------------------------------------------------
# CONFIGURATION - ENTER YOUR DETAILS HERE
# Keep this file private. Do not upload real credentials to a public GitHub repo.
# ---------------------------------------------------------------------------
# Local run: enter your details here. For GitHub Actions, repository secrets
# (if configured) safely override these values.
SENDER_EMAIL = "yourgmail@gmail.com"
GMAIL_APP_PASSWORD = "your-16-character-app-password"
RECIPIENT_EMAIL = "recipient@example.com"

import os
SENDER_EMAIL = os.getenv("GMAIL_ADDRESS", SENDER_EMAIL)
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", GMAIL_APP_PASSWORD)
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", RECIPIENT_EMAIL)

LATITUDE = 11.0168
LONGITUDE = 76.9558
LOCATION_NAME = "Coimbatore, Tamil Nadu"
TIMEZONE = "Asia/Kolkata"

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
INTERNATIONAL_RSS = (
    "https://news.google.com/rss/search?"
    + urllib.parse.urlencode({
        "q": "world international news when:1d",
        "hl": "en",
        "gl": "US",
        "ceid": "US:en",
    })
)
INDIA_RSS = (
    "https://news.google.com/rss/search?"
    + urllib.parse.urlencode({
        "q": "India news when:1d",
        "hl": "en-IN",
        "gl": "IN",
        "ceid": "IN:en",
    })
)

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
USER_AGENT = "WeatherNewsAgent/1.0"

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Freezing drizzle",
    57: "Heavy freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Severe thunderstorm with hail",
}


def local_now():
    return datetime.now(ZoneInfo(TIMEZONE))


def fetch_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        import json
        return json.loads(response.read().decode("utf-8"))


def fetch_weather():
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,weather_code,cloud_cover,wind_speed_10m"
        ),
        "daily": (
            "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max,precipitation_sum,sunrise,sunset"
        ),
        "timezone": TIMEZONE,
        "forecast_days": 1,
    }
    url = OPEN_METEO_URL + "?" + urllib.parse.urlencode(params)
    data = fetch_json(url)

    current = data["current"]
    daily = data["daily"]
    code = int(current.get("weather_code", -1))
    daily_code = int(daily["weather_code"][0])

    return {
        "location": LOCATION_NAME,
        "observed_at": current.get("time", "Unavailable").replace("T", " "),
        "condition": WMO_CODES.get(code, "Unknown"),
        "temperature": current.get("temperature_2m"),
        "feels_like": current.get("apparent_temperature"),
        "humidity": current.get("relative_humidity_2m"),
        "precipitation": current.get("precipitation"),
        "cloud_cover": current.get("cloud_cover"),
        "wind_speed": current.get("wind_speed_10m"),
        "today_condition": WMO_CODES.get(daily_code, "Unknown"),
        "min_temperature": daily["temperature_2m_min"][0],
        "max_temperature": daily["temperature_2m_max"][0],
        "rain_probability": daily["precipitation_probability_max"][0],
        "rain_total": daily["precipitation_sum"][0],
        "sunrise": daily["sunrise"][0].split("T")[-1],
        "sunset": daily["sunset"][0].split("T")[-1],
    }


def clean_text(value):
    """Remove markup and normalize whitespace from RSS text."""
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def fetch_news(feed_url, limit=2):
    request = urllib.request.Request(
        feed_url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        xml_data = response.read()

    root = ET.fromstring(xml_data)
    items = root.findall(".//item")
    stories = []

    for item in items:
        title = clean_text(item.findtext("title", default=""))
        description = clean_text(item.findtext("description", default=""))
        link = (item.findtext("link", default="") or "").strip()
        pub_date = clean_text(item.findtext("pubDate", default=""))
        source_element = item.find("source")
        source = clean_text(source_element.text if source_element is not None else "")

        if not title or not link:
            continue

        # RSS descriptions are used as source-based summaries. If a publisher
        # provides no snippet, avoid inventing details and clearly say so.
        summary = description if description else (
            "The RSS feed did not provide a summary. Open the article for the full report."
        )
        if len(summary) > 650:
            summary = summary[:647].rsplit(" ", 1)[0] + "..."

        stories.append({
            "title": title,
            "summary": summary,
            "link": link,
            "source": source or "Google News",
            "published": pub_date or "Publication time unavailable",
        })

        if len(stories) == limit:
            break

    return stories


def fetch_all_news():
    international = fetch_news(INTERNATIONAL_RSS, limit=2)
    india = fetch_news(INDIA_RSS, limit=2)

    if not international:
        raise RuntimeError("International news RSS returned no articles.")
    if not india:
        raise RuntimeError("Indian news RSS returned no articles.")

    return international, india


def safe(value, suffix=""):
    if value is None:
        return "N/A"
    if isinstance(value, (int, float)):
        return f"{value:g}{suffix}"
    return f"{value}{suffix}"


def weather_html(weather):
    rows = [
        ("Location", weather["location"]),
        ("Weather condition", weather["condition"]),
        ("Temperature", safe(weather["temperature"], " °C")),
        ("Feels like", safe(weather["feels_like"], " °C")),
        ("Humidity", safe(weather["humidity"], "%")),
        ("Wind speed", safe(weather["wind_speed"], " km/h")),
        ("Precipitation now", safe(weather["precipitation"], " mm")),
        ("Cloud cover", safe(weather["cloud_cover"], "%")),
        ("Today's forecast", weather["today_condition"]),
        ("Today's minimum / maximum", f'{safe(weather["min_temperature"], " °C")} / {safe(weather["max_temperature"], " °C")}'),
        ("Rain probability", safe(weather["rain_probability"], "%")),
        ("Expected rainfall", safe(weather["rain_total"], " mm")),
        ("Sunrise / sunset", f'{weather["sunrise"]} / {weather["sunset"]}'),
    ]

    table_rows = "".join(
        f"<tr><th>{html.escape(str(label))}</th><td>{html.escape(str(value))}</td></tr>"
        for label, value in rows
    )
    return f"""
    <table class="data-table">
      <thead><tr><th colspan="2">Live Weather Report</th></tr></thead>
      <tbody>{table_rows}</tbody>
    </table>
    <p class="note">Weather observed at: {html.escape(weather["observed_at"])}</p>
    """


def news_section(title, stories):
    cards = []
    for index, story in enumerate(stories, start=1):
        cards.append(f"""
        <article class="news-card">
          <div class="news-number">TOP STORY {index}</div>
          <h3><a href="{html.escape(story["link"], quote=True)}">{html.escape(story["title"])}</a></h3>
          <p>{html.escape(story["summary"])}</p>
          <div class="news-meta">
            {html.escape(story["source"])} · {html.escape(story["published"])}
          </div>
        </article>
        """)
    return f'<section><h2>{html.escape(title)}</h2>{"".join(cards)}</section>'


def build_email(weather, international, india):
    timestamp = local_now()
    subject = f"Daily Weather & News Update - {LOCATION_NAME} - {timestamp:%d %b %Y}"

    html_body = f"""<!doctype html>
    <html>
    <head>
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <style>
        body {{ margin:0; padding:20px; background:#f3f6fa; color:#182230;
               font-family:Arial,Helvetica,sans-serif; }}
        .container {{ max-width:720px; margin:auto; background:#ffffff;
                      border-radius:12px; padding:24px; }}
        h1 {{ margin:0 0 6px; font-size:25px; }}
        h2 {{ margin:28px 0 12px; padding-bottom:8px; border-bottom:2px solid #e6ebf2;
              font-size:19px; }}
        .sub {{ color:#64748b; font-size:13px; margin-bottom:22px; }}
        .data-table {{ width:100%; border-collapse:collapse; font-size:14px; }}
        .data-table th, .data-table td {{ padding:10px; border:1px solid #e2e8f0;
                                         text-align:left; }}
        .data-table thead th {{ background:#eaf1fb; }}
        .data-table tbody th {{ width:42%; background:#f8fafc; }}
        .news-card {{ padding:14px 0; border-bottom:1px solid #e7edf4; }}
        .news-card h3 {{ margin:6px 0 8px; font-size:16px; line-height:1.4; }}
        .news-card a {{ color:#1456a0; text-decoration:none; }}
        .news-card p {{ margin:0 0 8px; font-size:14px; line-height:1.6; }}
        .news-number {{ color:#64748b; font-size:11px; font-weight:bold; letter-spacing:1px; }}
        .news-meta, .note, footer {{ color:#64748b; font-size:12px; }}
        footer {{ margin-top:28px; border-top:1px solid #e7edf4; padding-top:14px; }}
      </style>
    </head>
    <body>
      <main class="container">
        <h1>Daily Weather & News Update</h1>
        <div class="sub">{html.escape(timestamp.strftime("%A, %d %B %Y · %I:%M %p IST"))}</div>
        {weather_html(weather)}
        {news_section("International Top 2 News", international)}
        {news_section("India Top 2 News", india)}
        <footer>
          Weather source: Open-Meteo. News source: Google News RSS and linked publishers.
          This is an automatically generated email.
        </footer>
      </main>
    </body>
    </html>"""

    plain_lines = [
        "DAILY WEATHER & NEWS UPDATE",
        timestamp.strftime("%A, %d %B %Y %I:%M %p IST"),
        "",
        "WEATHER",
    ]
    for label, value in [
        ("Location", weather["location"]),
        ("Condition", weather["condition"]),
        ("Temperature", safe(weather["temperature"], " °C")),
        ("Feels like", safe(weather["feels_like"], " °C")),
        ("Humidity", safe(weather["humidity"], "%")),
        ("Wind", safe(weather["wind_speed"], " km/h")),
        ("Rain probability", safe(weather["rain_probability"], "%")),
        ("Today's min/max", f'{safe(weather["min_temperature"], " °C")} / {safe(weather["max_temperature"], " °C")}'),
    ]:
        plain_lines.append(f"{label}: {value}")

    for section_title, stories in [
        ("INTERNATIONAL TOP 2 NEWS", international),
        ("INDIA TOP 2 NEWS", india),
    ]:
        plain_lines.extend(["", section_title])
        for number, story in enumerate(stories, start=1):
            plain_lines.extend([
                f"{number}. {story['title']}",
                story["summary"],
                f"Source: {story['source']} | {story['link']}",
                "",
            ])

    return subject, "\n".join(plain_lines), html_body


def send_email(subject, plain_body, html_body):
    sender = SENDER_EMAIL.strip()
    password = GMAIL_APP_PASSWORD.replace(" ", "").strip()
    recipients = [address.strip() for address in RECIPIENT_EMAIL.split(",") if address.strip()]

    if not sender or "@" not in sender:
        raise ValueError("Enter a valid SENDER_EMAIL in the configuration section.")
    if not password or password == "your-16-character-app-password":
        raise ValueError("Enter your Gmail App Password in the configuration section.")
    if not recipients or any("@" not in address for address in recipients):
        raise ValueError("Enter a valid RECIPIENT_EMAIL in the configuration section.")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = ", ".join(recipients)
    message["Date"] = format_datetime(local_now())
    message.set_content(plain_body)
    message.add_alternative(html_body, subtype="html")

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=30) as server:
        server.login(sender, password)
        server.send_message(message)

    # No recipient address or other details are printed.


def main():
    weather = fetch_weather()
    international, india = fetch_all_news()
    subject, plain_body, html_body = build_email(weather, international, india)
    send_email(subject, plain_body, html_body)
    print("Mail sent successfully")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Keep terminal output minimal; detailed diagnostics are intentionally hidden.
        print("Mail sending failed")


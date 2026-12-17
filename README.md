# 🌦️ Weather & News Agent

An automated Python-based Weather and News Reporting Agent that fetches current weather information, collects the latest international and Indian news, and sends a daily email report through Gmail.

## 🚀 Features

- **Weather Updates:** Fetches current weather information using the Open-Meteo API.
- **International News:** Collects the top 2 international news headlines.
- **Indian News:** Collects the top 2 Indian news headlines.
- **News Summaries:** Includes available summaries for each news article.
- **Email Notifications:** Sends weather and news reports directly to Gmail.
- **Automation:** Uses GitHub Actions to schedule daily email reports.
- **Environment Configuration:** Stores email credentials securely using environment variables.

## 🛠️ Technologies Used

- Python
- Open-Meteo API
- Google News RSS
- SMTP (Gmail)
- python-dotenv
- GitHub Actions

## 📁 Project Structure

```text
Weather-News-Agent/
│
├── main.py
├── .env
├── .gitignore
├── requirements.txt
│
└── .github/
    └── workflows/
        └── daily-report.yaml
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/Weather-News-Agent.git
cd Weather-News-Agent
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project directory:

```env
GMAIL_ADDRESS=yourgmail@gmail.com
GMAIL_APP_PASSWORD=your_app_password
RECIPIENT_EMAIL=receiver@gmail.com
```

Replace the sample values with your Gmail details.

**Important:** Never upload your `.env` file or Gmail App Password to GitHub.

### 4. Run the Application

```bash
python main.py
```

Expected successful output:

```text
Mail sent successfully
```

## 📧 Email Report Contents

The automated email includes:

1. Current weather report.
2. Top 2 international news headlines with available summaries.
3. Top 2 Indian news headlines with available summaries.

## ⏰ GitHub Actions Automation

The project uses GitHub Actions to execute the report automatically every day at **7:00 AM IST**.

To enable automation:

1. Open your GitHub repository.
2. Navigate to **Settings → Secrets and variables → Actions**.
3. Add the following repository secrets:

| Secret Name | Description |
|---|---|
| `GMAIL_ADDRESS` | Sender Gmail address |
| `GMAIL_APP_PASSWORD` | Gmail App Password |
| `RECIPIENT_EMAIL` | Receiver email address |

4. Open the **Actions** tab.
5. Select the daily report workflow.
6. Click **Run workflow** to test it manually.

GitHub scheduled workflows use UTC and may occasionally start later than the scheduled time.

## 🔐 Security

- Email credentials are stored using environment variables.
- `.env` is excluded from Git using `.gitignore`.
- GitHub Actions uses repository secrets for automated execution.

## 👩‍💻 Author

**Thibiksha G.**

GitHub: [Thibiksha](https://github.com/Thibiksha)

## 📄 License

This project is intended for educational and learning purposes.

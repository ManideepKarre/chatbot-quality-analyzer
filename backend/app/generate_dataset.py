"""
Generates a realistic synthetic dataset of customer-support chatbot
conversations with quality/sentiment/issue labels.

This stands in for the kind of conversation logs an AI Chatbot Analyst
(see: 24/7.ai experience) would review by hand. Having a labeled dataset
lets us train small supervised models instead of only using hand-written
rules, and gives the dashboard something realistic to visualize.
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

CATEGORIES = ["billing", "technical", "account", "shipping", "general"]

# Each category has the same underlying issue phrased in three tones, so
# the sentiment model has real lexical signal to learn from (independent
# of which category or how good the eventual bot response is).
CUSTOMER_MESSAGES = {
    "billing": {
        "Negative": [
            "This is ridiculous, I was charged TWICE this month and nobody has fixed it!",
            "I am furious - you billed me again after I already cancelled my subscription!",
            "Unacceptable. There's a fee on my invoice I never agreed to and I want it removed NOW.",
        ],
        "Neutral": [
            "Why was I charged twice this month?",
            "My invoice shows a fee I don't recognize, can you explain it?",
            "I was billed after I cancelled my subscription, can you check that?",
        ],
        "Positive": [
            "Hi! Quick question - could you help me understand a charge on my invoice?",
            "Thanks for your help earlier. Could you also explain this month's invoice fee?",
            "Hope you're doing well - I noticed an extra charge and wanted to check on it.",
        ],
    },
    "technical": {
        "Negative": [
            "Your app is COMPLETELY broken, it crashes every single time I open it, so frustrating!",
            "I've reset my password three times and it still won't let me in, this is a joke.",
            "The website has been down all day, this is costing me time and it's unacceptable.",
        ],
        "Neutral": [
            "The app keeps crashing every time I open it.",
            "I can't log in, it says my password is wrong even after reset.",
            "Your website is not loading on my phone.",
        ],
        "Positive": [
            "Hey team, just letting you know the upload button seems to not be working.",
            "Loving the new update, just noticed a small checkout error though.",
            "Quick heads up - I'm getting a 500 error at checkout, could you take a look?",
        ],
    },
    "account": {
        "Negative": [
            "My account got LOCKED for no reason and support has ignored me for days, fix this now.",
            "I've asked twice already to merge my accounts and nothing has happened, very disappointed.",
            "The verification code never arrives and I'm locked out, this is extremely frustrating.",
        ],
        "Neutral": [
            "How do I change the email linked to my account?",
            "I can't verify my identity, the OTP never arrives.",
            "I want to merge two accounts I accidentally created.",
        ],
        "Positive": [
            "Hi there, could you help me update the email on my account when you get a chance?",
            "Thanks for the quick replies so far - one more thing, my account seems locked.",
            "No rush, but could someone help me merge two accounts I created by mistake?",
        ],
    },
    "shipping": {
        "Negative": [
            "My package says DELIVERED but I never got it, this is the second time, unacceptable!",
            "The tracking number you gave me doesn't even work, I'm losing my patience here.",
            "My order arrived completely damaged and I'm furious, I want this fixed today.",
        ],
        "Neutral": [
            "My package says delivered but I never received it.",
            "Can you tell me where my order currently is?",
            "My order arrived damaged, what do I do?",
        ],
        "Positive": [
            "Hi! Just checking in on my order status when you have a moment, thanks!",
            "Thanks for the updates so far - is it possible to change my delivery address now?",
            "Hope you're having a good day - my tracking link doesn't seem to work, could you check?",
        ],
    },
    "general": {
        "Negative": [
            "I've been waiting forever for a real answer, does anyone actually work here?!",
            "Nobody ever explains your cancellation policy clearly, it's honestly frustrating.",
            "This is the third time I've had to ask the same question, come on.",
        ],
        "Neutral": [
            "What are your customer support hours?",
            "Do you offer student discounts?",
            "How do I contact a human agent?",
        ],
        "Positive": [
            "Hi! Just curious, do you offer any student discounts?",
            "Thanks for all the help this week - what are your support hours by the way?",
            "Quick question whenever you're free - is there a mobile app for this service?",
        ],
    },
}

GOOD_RESPONSES = [
    "I checked your account and see the duplicate charge from {date} — I've refunded $ {amt} and it should appear within 3-5 business days. Anything else I can help with?",
    "Sorry about that crash. It's a known issue on version 4.2 — updating to 4.3 in the app store fixes it. I can also email you a direct link if that's easier.",
    "I've reset your password manually and sent a new secure link to your registered email. Let me know once you're back in.",
    "Your package is currently at the regional hub and is scheduled to arrive tomorrow by 6pm. I'll also send you a live tracking link.",
    "I've updated your account email to the new address and sent a confirmation to both inboxes for security. You're all set.",
    "I'm really sorry your order arrived damaged. I've started a replacement shipment at no cost and it'll ship today.",
    "You can reach a human agent anytime via the chat button in the bottom right, or call us at the number on your invoice, 24/7.",
    "I've cancelled the subscription and confirmed no further charges will be made. You'll keep access until the end of the current billing period.",
]

POOR_RESPONSES = [
    "I don't understand your question. Can you rephrase?",
    "Please try again later.",
    "I'm sorry, I can't help with that. Is there anything else?",
    "That is not something I can assist with.",
    "Please refer to our website for more information.",
    "I don't have access to that information.",
    "Sorry, can you clarify what you mean?",
    "Please try again later.",
]

MEDIOCRE_RESPONSES = [
    "I understand your frustration. Let me look into your account, one moment please.",
    "Thanks for reaching out. I've noted your issue and a specialist will follow up within 24-48 hours.",
    "I can see your order in our system. It looks like it's still processing.",
    "You should be able to do that from your account settings page.",
    "I've escalated this to our billing team, they'll email you shortly.",
]

ESCALATION_PHRASES = [
    "I'm transferring you to a specialist who can help further.",
    "Let me connect you with a human agent for this.",
]


def build_row(idx: int, base_date: datetime):
    category = random.choice(CATEGORIES)

    # Sentiment is driven by the tone of the customer's own message text
    # (with a little noise), independent of category and bot quality -
    # this is what the sentiment model actually learns to detect.
    sentiment = random.choices(["Negative", "Neutral", "Positive"], weights=[35, 45, 20])[0]
    message_pool = CUSTOMER_MESSAGES[category][sentiment]
    customer_message = random.choice(message_pool)
    if random.random() < 0.08:  # small label noise, mirrors real annotation disagreement
        sentiment = random.choice(["Negative", "Neutral", "Positive"])

    quality_roll = random.random()
    if quality_roll < 0.40:
        quality_label = "Good"
        bot_response = random.choice(GOOD_RESPONSES).format(
            date=(base_date - timedelta(days=random.randint(1, 10))).strftime("%b %d"),
            amt=round(random.uniform(5, 80), 2),
        )
        resolved = True
        response_time = round(random.uniform(3, 25), 1)
    elif quality_roll < 0.72:
        quality_label = "Needs Improvement"
        bot_response = random.choice(MEDIOCRE_RESPONSES)
        resolved = random.random() < 0.35
        response_time = round(random.uniform(15, 60), 1)
    else:
        quality_label = "Poor"
        bot_response = random.choice(POOR_RESPONSES)
        resolved = False
        response_time = round(random.uniform(30, 120), 1)

    escalated = False
    if quality_label != "Good" and random.random() < 0.30:
        bot_response += " " + random.choice(ESCALATION_PHRASES)
        escalated = True

    # Small label noise: real QA annotators disagree on borderline cases
    # ~6% of the time. Without this the templated text makes the quality
    # model trivially separable (100% accuracy), which doesn't reflect
    # how messy real labeled support data is.
    if random.random() < 0.06:
        quality_label = random.choice(["Good", "Needs Improvement", "Poor"])

    issues = []
    lower = bot_response.lower()
    if "try again later" in lower or "don't understand" in lower or "can't help" in lower:
        issues.append("generic_unhelpful_response")
    if not resolved:
        issues.append("no_clear_resolution")
    if response_time > 45:
        issues.append("slow_response")
    if escalated:
        issues.append("escalated")
    if len(bot_response.split()) < 8:
        issues.append("too_short")

    ts = base_date - timedelta(days=random.randint(0, 89), hours=random.randint(0, 23))

    return {
        "conversation_id": f"CONV-{idx:05d}",
        "timestamp": ts.isoformat(),
        "category": category,
        "customer_message": customer_message,
        "bot_response": bot_response,
        "response_time_seconds": response_time,
        "resolved": resolved,
        "escalated": escalated,
        "quality_label": quality_label,
        "sentiment_label": sentiment,
        "issue_tags": ";".join(issues),
    }


def main(n=600):
    base_date = datetime(2026, 8, 22)
    out_path = Path(__file__).resolve().parent.parent / "data" / "conversations.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [build_row(i, base_date) for i in range(1, n + 1)]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} conversations to {out_path}")


if __name__ == "__main__":
    main()

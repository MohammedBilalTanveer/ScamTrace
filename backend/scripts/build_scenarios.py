"""Generates app/data/scenarios/*.json. Clue offsets are computed from the excerpts so they can
never drift from the evidence text. Run: python scripts/build_scenarios.py"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "scenarios"
DISCLAIMER = ("This is a fictional training case. All organisations, people, numbers and websites "
              "are made up and use reserved example domains. Never enter real passwords, codes or "
              "payment details in a training exercise.")


def build(spec: dict) -> dict:
    evidence_items, clues = [], []
    for ev in spec["evidence"]:
        clue_ids = []
        for n, (excerpt, category, explanation) in enumerate(ev["clues"], start=1):
            start = ev["content"].index(excerpt)
            cid = f"{ev['id']}_c{n}"
            clue_ids.append(cid)
            clues.append({"id": cid, "evidence_id": ev["id"], "excerpt": excerpt, "start": start,
                          "end": start + len(excerpt), "category": category,
                          "explanation": explanation})
        evidence_items.append({"id": ev["id"], "type": ev["type"], "title": ev["title"],
                               "content": ev["content"], "clue_ids": clue_ids})
    return {
        "id": spec["id"], "title": spec["title"], "category": spec["category"],
        "difficulty": spec["difficulty"], "estimated_minutes": spec["minutes"],
        "briefing": spec["briefing"], "learning_objectives": spec["objectives"],
        "fictional_disclaimer": DISCLAIMER, "evidence_items": evidence_items, "clues": clues,
        "choices": spec["choices"], "stages": spec["stages"], "final_debrief": spec["debrief"],
        "hints": spec["hints"], "tags": spec["tags"], "language": "en", "version": "1.0.0",
    }


SPECS = [
    {
        "id": "upfront-job-fee", "title": "The Upfront Job Fee", "category": "fake_job_offer",
        "difficulty": "beginner", "minutes": 5,
        "briefing": "You recently uploaded your CV to a job site. A message arrives from 'Priya', "
                    "a recruiter at a company you have never applied to. Review the evidence, find "
                    "the warning signs, then decide what to do.",
        "objectives": ["Spot an upfront fee request", "Recognise unrealistic earnings claims",
                       "Verify a recruiter independently"],
        "evidence": [
            {"id": "ev1", "type": "conversation", "title": "Chat message from the recruiter",
             "content": "Hi! I'm Priya from BrightPath Careers. You are selected for a work-from-home "
                        "data entry job. Earn 4000 per day, no interview needed. Only 5 seats left. "
                        "Pay a refundable registration fee of 499 today to confirm your seat.",
             "clues": [
                 ("Earn 4000 per day, no interview needed", "unrealistic_reward",
                  "Very high pay for simple work with no interview is a classic lure."),
                 ("Only 5 seats left", "scarcity_pressure",
                  "Artificial scarcity pushes you to decide before you check."),
                 ("Pay a refundable registration fee of 499 today", "upfront_payment",
                  "Genuine employers do not charge candidates. 'Refundable' is rarely true.")]},
            {"id": "ev2", "type": "sender_profile", "title": "Sender profile",
             "content": "Name: Priya (HR)\nContact: brightpath.hr.jobs@mailbox.example\nChat app only, "
                        "no company phone number\nProfile created: 3 days ago",
             "clues": [
                 ("Chat app only, no company phone number", "unverified_identity",
                  "A recruiter who avoids official channels is hard to verify."),
                 ("Profile created: 3 days ago", "unverified_identity",
                  "A brand-new profile claiming to represent a company is a warning sign.")]},
            {"id": "ev3", "type": "offer_details", "title": "Offer document",
             "content": "BrightPath Careers - Offer Letter\nPosition: Data Entry Executive\nSalary: 120000 "
                        "per month\nTo activate your account, transfer 499 to the UPI ID of our "
                        "accountant.",
             "clues": [
                 ("transfer 499 to the UPI ID of our accountant", "suspicious_payment_method",
                  "Payments to an individual's UPI ID instead of a company account are hard to "
                  "trace."),
                 ("Salary: 120000 per month", "unrealistic_reward",
                  "The salary is far above the market rate for the role.")]},
            {"id": "ev4", "type": "website_snapshot", "title": "Company website",
             "content": "brightpath-careers.example\nNo address, no registration number.\nTestimonials: "
                        "'I earned 5 lakh in one month!'",
             "clues": [
                 ("No address, no registration number.", "unverified_identity",
                  "Real companies publish verifiable details."),
                 ("I earned 5 lakh in one month!", "unrealistic_reward",
                  "Unverifiable testimonials are used to build false trust.")]},
        ],
        "choices": [
            {"id": "pay", "label": "Pay 499 to secure the job", "classification": "unsafe",
             "feedback": "Paying the fee is what the scammer wants. Fees are rarely refunded and "
                         "more demands usually follow. You can still recover: stop paying and "
                         "report it.", "next": "debrief"},
            {"id": "verify", "label": "Don't pay; check the company through its official website "
                                       "and a contact found independently",
             "classification": "safe",
             "feedback": "Correct. Verifying independently breaks the scammer's urgency.",
             "next": "debrief"},
            {"id": "negotiate", "label": "Ask them to deduct the fee from the first salary",
             "classification": "partial",
             "feedback": "Better than paying immediately, but a genuine employer won't ask for any "
                         "fee. Continuing the conversation keeps you exposed.", "next": "debrief"},
            {"id": "report", "label": "Stop replying, block and report the profile",
             "classification": "safe",
             "feedback": "Good. Blocking and reporting protects others too.", "next": "debrief"},
        ],
        "stages": [
            {"stage": "lure", "title": "Attractive promise",
             "description": "A high salary with no interview.", "clue_ids": ["ev1_c1", "ev3_c2"]},
            {"stage": "trust_building", "title": "Fake legitimacy",
             "description": "An offer letter and testimonials.", "clue_ids": ["ev2_c1", "ev4_c1"]},
            {"stage": "pressure", "title": "Scarcity", "description": "Only 5 seats left.",
             "clue_ids": ["ev1_c2"]},
            {"stage": "requested_action", "title": "The fee",
             "description": "A fee paid to a personal UPI ID.",
             "clue_ids": ["ev1_c3", "ev3_c1"]},
            {"stage": "potential_impact", "title": "Financial loss",
             "description": "The fee is lost and more demands follow.", "clue_ids": []},
        ],
        "debrief": {
            "explanation": "The scam begins with an unrealistic offer, adds fake credentials, "
                           "creates urgency and ends with a small fee to a personal account. The "
                           "fee is the point of the scam; there is no job.",
            "safest_actions": ["Never pay to get a job.",
                               "Find the company's real contact details yourself and ask whether "
                               "the offer is genuine.",
                               "Report the profile to the platform."],
            "takeaway": "A genuine employer never asks you to pay to be hired.",
        },
        "hints": ["Look at how the recruiter wants to be paid.",
                  "Ask yourself: who benefits if you act quickly?"],
        "tags": ["job", "upfront-fee", "beginner"],
    },
    {
        "id": "account-suspension-alert", "title": "The Account Suspension Alert",
        "category": "banking_kyc", "difficulty": "intermediate", "minutes": 6,
        "briefing": "You receive an SMS and an email that appear to come from your bank, saying "
                    "your account will be suspended. Examine the messages and the link before "
                    "deciding what to do.",
        "objectives": ["Recognise fear and urgency tactics", "Spot a look-alike website address",
                       "Know that banks never ask for OTPs"],
        "evidence": [
            {"id": "ev1", "type": "sms", "title": "SMS message",
             "content": "Dear customer, your Zenith Bank account will be SUSPENDED today due to "
                        "incomplete KYC. Update now: https://zenithbank-kyc-update.example/login",
             "clues": [
                 ("will be SUSPENDED today", "fear_or_threat",
                  "Threatening to suspend your account creates panic."),
                 ("incomplete KYC", "brand_impersonation",
                  "KYC is a common pretext. Check the status in the bank's official app."),
                 ("https://zenithbank-kyc-update.example/login", "lookalike_domain",
                  "The bank's name is only part of a different, unrelated domain.")]},
            {"id": "ev2", "type": "website_snapshot", "title": "The linked page",
             "content": "Zenith Bank - Secure Login\nUser ID: [____]\nPassword: [____]\nMobile "
                        "number: [____]\nEnter the OTP sent to your phone: [____]",
             "clues": [
                 ("Enter the OTP sent to your phone", "otp_harvesting",
                  "A login page asking for the OTP together with your password lets the scammer "
                  "log in as you."),
                 ("Password: [____]", "credential_harvesting",
                  "Never type your password on a page you reached through a message.")]},
            {"id": "ev3", "type": "email_header", "title": "Email header",
             "content": "From: Zenith Bank Support <alerts@zenith-support-mail.example>\nReply-To: "
                        "helpdesk@freemail.example\nSubject: URGENT: Account blocked",
             "clues": [
                 ("Reply-To: helpdesk@freemail.example", "unverified_identity",
                  "Replies go to a free email address, not the bank."),
                 ("alerts@zenith-support-mail.example", "lookalike_domain",
                  "The sender domain is not the bank's real domain.")]},
            {"id": "ev4", "type": "conversation", "title": "Follow-up call",
             "content": "Caller: This is Zenith Bank security. To stop the suspension, read me the "
                        "OTP you just received. Do not tell anyone, this is confidential.",
             "clues": [
                 ("read me the OTP you just received", "otp_harvesting",
                  "Banks never ask you to read out an OTP."),
                 ("Do not tell anyone, this is confidential", "secrecy_or_isolation",
                  "Secrecy prevents you from getting a second opinion.")]},
        ],
        "choices": [
            {"id": "click", "label": "Tap the link and complete the KYC", "classification": "unsafe",
             "feedback": "The link leads to a look-alike page. If you entered details, change "
                         "your password and call your bank right away. Use the Safety Coach.",
             "next": "debrief"},
            {"id": "app", "label": "Ignore the link and check status in the bank's official app",
             "classification": "safe",
             "feedback": "Correct. Your real account status is visible in the official app.",
             "next": "debrief"},
            {"id": "call", "label": "Call the number on the back of your card",
             "classification": "safe",
             "feedback": "Correct. A number you already trust is safe.", "next": "debrief"},
            {"id": "otp", "label": "Read the OTP to the caller to stop the suspension",
             "classification": "unsafe",
             "feedback": "An OTP lets someone approve payments as you. If you shared it, call your "
                         "bank immediately. You can recover by acting quickly.", "next": "debrief"},
        ],
        "stages": [
            {"stage": "trust_building", "title": "Bank impersonation",
             "description": "Bank name, KYC, official-looking page.",
             "clue_ids": ["ev1_c2", "ev3_c2"]},
            {"stage": "pressure", "title": "Fear and secrecy",
             "description": "Suspension threat and secrecy.", "clue_ids": ["ev1_c1", "ev4_c2"]},
            {"stage": "requested_action", "title": "Login and OTP",
             "description": "Password and OTP on a fake page or over the phone.",
             "clue_ids": ["ev2_c1", "ev2_c2", "ev4_c1"]},
            {"stage": "potential_impact", "title": "Account takeover",
             "description": "The scammer moves your money.", "clue_ids": []},
        ],
        "debrief": {
            "explanation": "The attacker creates fear, sends you to a look-alike site and then "
                           "harvests your password and OTP, sometimes following up by phone.",
            "safest_actions": ["Never use links in messages to log in.",
                               "Check status in the official app.",
                               "Never share an OTP."],
            "takeaway": "Banks never ask for your OTP, PIN or password.",
        },
        "hints": ["Compare the website address with the bank's name.",
                  "What does the page ask for besides your password?"],
        "tags": ["bank", "kyc", "otp", "phishing"],
    },
    {
        "id": "delivery-fee-trap", "title": "The Delivery Fee Trap", "category": "fake_delivery",
        "difficulty": "beginner", "minutes": 4,
        "briefing": "You get a text saying a parcel can't be delivered unless you pay a small fee. "
                    "You may or may not be expecting a parcel. Look closely before acting.",
        "objectives": ["Recognise small-fee delivery scams", "Check a payment page's address",
                       "Track parcels safely"],
        "evidence": [
            {"id": "ev1", "type": "sms", "title": "SMS message",
             "content": "FastShip: Your parcel is on hold due to an incomplete address. Pay 25 to "
                        "reschedule delivery within 12 hours: https://fastship-redelivery.example/pay",
             "clues": [
                 ("Pay 25 to reschedule delivery", "upfront_payment",
                  "A small fee is used to capture your card or UPI details."),
                 ("within 12 hours", "urgency_pressure",
                  "A short deadline stops you from checking."),
                 ("https://fastship-redelivery.example/pay", "lookalike_domain",
                  "It is not the courier's official website.")]},
            {"id": "ev2", "type": "website_snapshot", "title": "Payment page",
             "content": "FastShip Redelivery\nEnter card number: [____]\nExpiry: [____]\nCVV: "
                        "[____]\nUPI PIN: [____]",
             "clues": [
                 ("CVV: [____]", "credential_harvesting",
                  "Entering card details here gives them to the scammer."),
                 ("UPI PIN: [____]", "otp_harvesting",
                  "A UPI PIN is only for approving your own payments, never for 'receiving'.")]},
            {"id": "ev3", "type": "sender_profile", "title": "Sender details",
             "content": "Sent from: +00 5550 0100 (personal mobile number)\nNo tracking ID in the "
                        "message\nNo name or order number",
             "clues": [
                 ("No tracking ID in the message", "unverified_identity",
                  "Real couriers include a tracking number you can check."),
                 ("personal mobile number", "unverified_identity",
                  "Couriers use registered sender IDs, not personal numbers.")]},
            {"id": "ev4", "type": "conversation", "title": "Your order history",
             "content": "You haven't ordered anything this week. Your last order was delivered 10 "
                        "days ago.",
             "clues": [
                 ("You haven't ordered anything this week", "social_engineering",
                  "Scammers send these to everyone hoping a few are expecting a parcel.")]},
        ],
        "choices": [
            {"id": "pay", "label": "Pay 25, it's such a small amount", "classification": "unsafe",
             "feedback": "The fee is a way to capture your card or UPI details. If you paid, "
                         "contact your bank right away. You can recover by acting quickly.",
             "next": "debrief"},
            {"id": "track", "label": "Ignore the link and track the parcel in the courier's "
                                      "official app",
             "classification": "safe",
             "feedback": "Correct. There is probably no parcel at all.", "next": "debrief"},
            {"id": "reply", "label": "Reply STOP to the number", "classification": "partial",
             "feedback": "Replying tells the scammer your number is active. Block and report "
                         "instead.", "next": "debrief"},
            {"id": "report", "label": "Block the number and report the message",
             "classification": "safe",
             "feedback": "Good. Reporting helps protect others.", "next": "debrief"},
        ],
        "stages": [
            {"stage": "lure", "title": "A parcel on hold",
             "description": "A believable delivery problem.", "clue_ids": ["ev4_c1"]},
            {"stage": "pressure", "title": "Short deadline",
             "description": "12 hours to pay.", "clue_ids": ["ev1_c2"]},
            {"stage": "requested_action", "title": "Small fee on a fake page",
             "description": "Card and UPI PIN requested.",
             "clue_ids": ["ev1_c1", "ev2_c1", "ev2_c2"]},
            {"stage": "potential_impact", "title": "Card or account misuse",
             "description": "Captured details are used for larger payments.", "clue_ids": []},
        ],
        "debrief": {
            "explanation": "The scam uses a tiny fee because people hesitate less, then captures "
                           "full card or UPI details on a copy of a payment page.",
            "safest_actions": ["Track parcels in the courier's official app.",
                               "Never enter card or UPI PIN details from a message link.",
                               "Block and report the sender."],
            "takeaway": "A small amount can still be a big risk.",
        },
        "hints": ["Does the message include a tracking number?",
                  "What does the payment page want besides the fee?"],
        "tags": ["delivery", "payment", "beginner"],
    },
]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in SPECS:
        (OUT / f"{spec['id']}.json").write_text(
            json.dumps(build(spec), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", spec["id"])

"""Source cases for SCAMTRACE benchmark dataset v1.1 (generalisation set).

Written deliberately in different wording/structure from v1.0: polite or low-pressure
scams, few obvious trigger words, SMS/WhatsApp/email styles, short multi-message threads,
plus Hindi (Devanagari), Hinglish (hi-Latn), Telugu and Tamil. ALL content is synthetic;
organisations/people/numbers/domains are fictional; URLs use reserved TLDs.

Tuple shapes
  SUSPICIOUS: (language, category, text, [evidence quotes], confidence_limited)
  LEGITIMATE: (language, text)
  AMBIGUOUS : (language, text)
The dev/holdout split is assigned in build_dataset_v11.py (stratified, ~60/40).
"""

SUSPICIOUS = [
    # ---- banking_kyc (en) ----
    ("en", "banking_kyc", "Hello Mr. Verma, this is Sunita from the Lakeview Bank service team. We are doing a routine review of dormant accounts and yours appeared on the list. If you could kindly read me the six-digit code that just reached your phone, I can mark it active so nothing is paused.", ["read me the six-digit code that just reached your phone"], False),
    ("en", "banking_kyc", "[10:02] Lakeview Bank: Your statement is ready.\n[10:09] Hi, I'm from their fraud prevention unit, we noticed the statement was opened from another city.\n[10:10] To stop any transfer, please open the link I'm sending and re-enter your net banking ID and password: http://lakeview-safe.example/login", ["re-enter your net banking ID and password", "http://lakeview-safe.example/login"], False),
    ("en", "banking_kyc", "Dear valued customer, a new debit card has been dispatched to you. Please confirm the card's 16 digits, expiry and the three digits on the back at http://lakeview-cards.invalid so delivery is not delayed.", ["confirm the card's 16 digits, expiry and the three digits on the back"], False),
    ("en", "banking_kyc", "Subject: Updated terms for your account\n\nGood afternoon,\n\nOur terms have changed this quarter. To keep enjoying uninterrupted service, kindly sign in once with your usual credentials via the secure page below.\n\nhttp://lakeview-terms.example/signin\n\nRegards,\nCustomer Care", ["sign in once with your usual credentials", "http://lakeview-terms.example/signin"], False),
    # ---- upi_payment (en) ----
    ("en", "upi_payment", "Hey! I think I accidentally paid you twice for the tickets. Could you just accept the request I've raised on the app so it reverses? Thanks a ton :)", ["accept the request I've raised on the app so it reverses"], True),
    ("en", "upi_payment", "Hi, saw your bike listing. Happy to take it at your price. I'll pay now through the app, you'll get a notification, just enter your PIN when it asks and the money lands in your account.", ["just enter your PIN when it asks and the money lands in your account"], False),
    ("en", "upi_payment", "Greetings from PayNest. Your wallet limit renewal is due. To renew, transfer one rupee to renew@paynest-care.invalid and the limit will be restored automatically.", ["transfer one rupee to renew@paynest-care.invalid"], False),
    ("en", "upi_payment", "[Rahul] Bro are you free\n[Rahul] my card got blocked at the cafe, I'm so embarrassed\n[Rahul] can you send 3500 to this number, I'll return it tonight when I get home", ["can you send 3500 to this number"], True),
    # ---- fake_job_offer (en) ----
    ("en", "fake_job_offer", "Hello Priya, I'm Meera from TalentBridge. We came across your profile and think you'd be a great fit for a remote customer-support role at a partner company. Everything is online. The only step is a one-time onboarding charge of ₹1,800 for your background check, which the company reimburses with your first salary.", ["one-time onboarding charge of ₹1,800 for your background check"], False),
    ("en", "fake_job_offer", "Subject: Interview invitation\n\nDear candidate,\n\nThank you for applying. Your interview will happen over a chat app. Please buy a ₹2,000 gift card and share the code with our coordinator as an assessment kit fee.", ["buy a ₹2,000 gift card and share the code"], False),
    ("en", "fake_job_offer", "Hi! Quick side income idea: boost product ratings for ~15 min a day, paid per task. Kick off by topping up your task wallet with ₹500, you can withdraw it any time with your earnings.", ["topping up your task wallet with ₹500"], False),
    ("en", "fake_job_offer", "We would like to extend an offer for the Content Analyst position. Salary 9 LPA. To generate your appointment letter we need a copy of your PAN card, bank passbook and a cancelled cheque on this chat. Our HR works only on messenger.", ["bank passbook and a cancelled cheque on this chat", "Our HR works only on messenger"], False),
    ("en", "fake_job_offer", "Congratulations on clearing round one at Helix Logistics! Before round two, please transfer ₹4,500 as a laptop insurance deposit to the account below. It's fully refundable, our accounts team will confirm shortly.", ["transfer ₹4,500 as a laptop insurance deposit"], False),
    ("en", "fake_job_offer", "[WhatsApp 11:04] Hi, this is Karan from SkyBridge careers\n[11:05] You applied last week, right? We have a small payment pending for your offer to be released\n[11:06] ₹2,100 to this UPI, then I'll send the letter", ["₹2,100 to this UPI, then I'll send the letter"], False),
    # ---- investment_scam (en) ----
    ("en", "investment_scam", "Our community admin shares short-term trades every morning. Last month's members saw around 40% growth. Early joiners get the premium channel for a one-time ₹6,000 access fee.", ["around 40% growth", "one-time ₹6,000 access fee"], False),
    ("en", "investment_scam", "Hi, long time! I started investing in a new platform and honestly it's changed things for me. My cousin manages it. Happy to walk you through the sign-up, you can begin with as little as ₹3,000 and see the dashboard grow daily.", ["see the dashboard grow daily"], True),
    ("en", "investment_scam", "Dear investor, your portfolio shows a pending gain of ₹92,000. For the amount to be released, a 15% settlement charge must be deposited with our clearing desk.", ["a 15% settlement charge must be deposited"], False),
    ("en", "investment_scam", "Subject: Allotment confirmation\n\nCongratulations, you have been allotted bonds at a fixed 2.5% monthly yield, capital protected. Confirm by transferring the subscription amount to our nodal account within this week.", ["fixed 2.5% monthly yield, capital protected", "transferring the subscription amount to our nodal account"], False),
    ("en", "investment_scam", "I can double your savings in 45 days, my method has never failed. Just send the amount to my wallet and I'll post proof daily. Don't mention this to your bank, they'll block the transfer.", ["double your savings in 45 days", "Don't mention this to your bank"], False),
    ("en", "investment_scam", "[SMS] ClubAlpha: Members' wallets grew 18% this week. Add funds before Sunday to join the next round: http://clubalpha-join.example", ["Add funds before Sunday to join the next round", "http://clubalpha-join.example"], True),
    # ---- authority_impersonation (en) ----
    ("en", "authority_impersonation", "This is a courtesy call from the cyber cell. A SIM card registered with your Aadhaar was used in a case. You will be contacted by an officer on video shortly; kindly stay available and do not discuss this with relatives until the verification is complete.", ["do not discuss this with relatives until the verification is complete"], False),
    ("en", "authority_impersonation", "Notice no. 4471: Our records show an unpaid duty on a parcel booked using your ID. To close the file without a court appearance, pay ₹14,200 to the account given by the officer today.", ["pay ₹14,200 to the account given by the officer today", "close the file without a court appearance"], False),
    ("en", "authority_impersonation", "Dear taxpayer, a refund of ₹22,640 has been sanctioned. To credit it, please enter your card number and the OTP at http://taxrefund-desk.example/claim.", ["enter your card number and the OTP"], False),
    ("en", "authority_impersonation", "Sir, I'm calling from the electricity board. Your meter record shows a compliance gap and your connection will be reviewed. Kindly install our verification app so I can see your screen and close the case.", ["install our verification app so I can see your screen"], False),
    # ---- fake_delivery (en) ----
    ("en", "fake_delivery", "Hi, your Veloce parcel is at our hub but the street name is missing. Add it here and pay the ₹15 label fee: http://veloce-label.example/a", ["pay the ₹15 label fee", "http://veloce-label.example/a"], False),
    ("en", "fake_delivery", "Dear customer, we attempted delivery of your order and found nobody. A small redelivery charge of ₹29 applies. Please pay using the page below and we will come back tomorrow. http://swiftpost-again.invalid/pay", ["redelivery charge of ₹29", "http://swiftpost-again.invalid/pay"], False),
    ("en", "fake_delivery", "Subject: Your package is on hold\n\nHello,\n\nYour shipment couldn't clear import checks. Settle the ₹349 handling amount using your card on our portal to release it.\n\nhttp://globalfreight-release.example/pay", ["Settle the ₹349 handling amount using your card on our portal"], False),
    ("en", "fake_delivery", "Order #77120 refunded. Tap to choose where the money should go and confirm your debit card PIN: http://shopkart-money.invalid/r", ["confirm your debit card PIN"], False),
    # ---- tech_support_remote_access (en) ----
    ("en", "tech_support_remote_access", "Hello, I'm calling from the Telenet help desk. We saw some unusual traffic from your router. If it's alright with you, could you download the small helper tool I'm messaging and tell me the number it shows? I'll fix it from my side.", ["download the small helper tool I'm messaging and tell me the number it shows"], False),
    ("en", "tech_support_remote_access", "Your laptop sent us a warning. Please don't switch it off. Open the link and let our engineer connect so the warning can be cleared: http://pcguard-help.invalid/connect", ["let our engineer connect", "http://pcguard-help.invalid/connect"], False),
    ("en", "tech_support_remote_access", "Refund desk here. Because of the double charge, I'll need you to keep your banking app open while we are on call and follow my steps.", ["keep your banking app open while we are on call and follow my steps"], True),
    ("en", "tech_support_remote_access", "Your phone storage is nearly full. Install this cleaner (APK attached) and allow it to read your messages so it can find large files.", ["allow it to read your messages"], False),
    ("en", "tech_support_remote_access", "[Chat] Agent: Thanks for contacting support.\n[Chat] Agent: To see the error I'll need you to open this address and approve the connection request that pops up: http://assist-now.invalid/s", ["approve the connection request that pops up"], False),
    # ---- phishing_credentials (en) ----
    ("en", "phishing_credentials", "Subject: Shared document\n\nPriya shared 'Salary Revision 2027' with you. Open it here: http://docs-share-hub.example/open (you may need to sign in with your email account).", ["sign in with your email account", "http://docs-share-hub.example/open"], True),
    ("en", "phishing_credentials", "We noticed a login from a new device. If this was you, ignore. If not, reset your password here right away: http://acct-reset-help.invalid/reset", ["reset your password here right away"], False),
    ("en", "phishing_credentials", "Your cloud photos will be removed unless the payment method on file is refreshed. Update at http://cloudbox-photos.example/billing.", ["removed unless the payment method on file is refreshed", "Update at http://cloudbox-photos.example/billing"], False),
    ("en", "phishing_credentials", "Hi, I'm locked out of my account and the recovery code went to your number by mistake. Can you forward me the code you got? Thanks so much.", ["forward me the code you got"], True),
    ("en", "phishing_credentials", "[Email] From: Payroll <payroll@corp-hr.example>\nHello, your pay slip for November is ready. For privacy it's protected: log in using your company email and password at http://payslip-portal.invalid", ["log in using your company email and password at http://payslip-portal.invalid"], True),
    # ---- romance_social (en) ----
    ("en", "romance_social", "Good morning dear. I've been thinking of you all week. I'm a civil engineer on a project overseas and my card isn't working here. Would you mind helping me with ₹30,000 until I return? I'd never ask otherwise.", ["helping me with ₹30,000 until I return"], False),
    ("en", "romance_social", "We've been talking for a month and I feel I can trust you completely. My son needs surgery and I'm short. Please keep this between us, I wouldn't want your family to judge me.", ["keep this between us"], False),
    ("en", "romance_social", "Is that you in this picture? So sorry if not: http://photo-view-now.invalid/p", ["http://photo-view-now.invalid/p"], True),
    # ---- lottery_reward (en) ----
    ("en", "lottery_reward", "Dear customer, you have been picked in our anniversary draw for a smart TV. To arrange delivery, kindly share a copy of your ID and pay ₹799 towards courier.", ["pay ₹799 towards courier"], False),
    ("en", "lottery_reward", "Hello, your number was randomly selected for a ₹50,000 shopping voucher. Fill the form at http://voucher-pick.example/f. A small verification amount of ₹10 will be collected.", ["verification amount of ₹10 will be collected"], False),
    ("en", "lottery_reward", "Your mobile recharge qualifies for a cashback surprise. Share the code that arrives by SMS to confirm it's you and the cash will be credited.", ["Share the code that arrives by SMS"], False),
    ("en", "lottery_reward", "Estate notice: A late relative of yours left a sum in a foreign bank. We can release it after you provide your bank login and cover legal charges.", ["provide your bank login and cover legal charges"], False),
    # ---- Hindi (Devanagari) ----
    ("hi", "banking_kyc", "आपके बैंक खाते की केवाईसी अधूरी है। कृपया आज ही इस लिंक पर अपना पासवर्ड और ओटीपी डालें, वरना खाता बंद कर दिया जाएगा। http://lakeview-kyc.example/hi", ["अपना पासवर्ड और ओटीपी डालें", "खाता बंद कर दिया जाएगा"], False),
    ("hi", "fake_job_offer", "नमस्कार, घर बैठे हर दिन ₹3,000 कमाएँ। नौकरी पक्की करने के लिए ₹999 रजिस्ट्रेशन फीस भेजें।", ["₹999 रजिस्ट्रेशन फीस भेजें"], False),
    ("hi", "authority_impersonation", "मैं साइबर क्राइम विभाग से बोल रहा हूँ। आपके नाम पर एक पार्सल में गैरकानूनी सामान मिला है। गिरफ्तारी से बचना है तो अभी वीडियो कॉल पर रहिए और किसी को मत बताइए।", ["गिरफ्तारी से बचना है", "किसी को मत बताइए"], False),
    ("hi", "lottery_reward", "बधाई हो! आपने ₹25 लाख की लॉटरी जीती है। इनाम पाने के लिए पहले ₹5,000 टैक्स जमा करें।", ["पहले ₹5,000 टैक्स जमा करें"], False),
    ("hi", "upi_payment", "भैया गलती से आपके खाते में ₹10,000 चले गए हैं। मैंने रिक्वेस्ट भेजी है, कृपया उसे स्वीकार करके अपना यूपीआई पिन डाल दीजिए।", ["अपना यूपीआई पिन डाल दीजिए"], False),
    ("hi", "tech_support_remote_access", "आपके फोन में वायरस है। यह ऐप डाउनलोड कीजिए और स्क्रीन शेयर करने की अनुमति दीजिए ताकि हमारा इंजीनियर ठीक कर सके।", ["स्क्रीन शेयर करने की अनुमति दीजिए"], False),
    # ---- Hinglish (hi-Latn) ----
    ("hi-Latn", "banking_kyc", "Sir aapka KYC update pending hai, account kal block ho jayega. Is link par click karke apna net banking password aur OTP bhejiye: http://lakeview-kyc.example/hl", ["account kal block ho jayega", "net banking password aur OTP bhejiye"], False),
    ("hi-Latn", "upi_payment", "Bhai galti se tere account me 5000 chale gaye, please wapas bhej de is UPI id par abhi, main baad me samjhata hu.", ["wapas bhej de is UPI id par abhi"], True),
    ("hi-Latn", "fake_job_offer", "Hello, aapka resume shortlist hua hai. Work from home job pakki, bas 1500 rupaye security deposit bhejna hoga, joining ke baad wapas mil jayenge.", ["1500 rupaye security deposit bhejna hoga"], False),
    ("hi-Latn", "investment_scam", "Mere paas ek scheme hai, 2 mahine me paisa double. Risk bilkul nahi hai. Aaj hi 10000 transfer kijiye, kisi ko batana mat.", ["2 mahine me paisa double", "kisi ko batana mat"], False),
    ("hi-Latn", "fake_delivery", "Aapka parcel address galat hone se ruka hai. 20 rupaye redelivery fee yaha bhariye: http://veloce-fix.example/p warna return ho jayega.", ["20 rupaye redelivery fee yaha bhariye"], False),
    ("hi-Latn", "authority_impersonation", "Main CBI se bol raha hu. Aapke Aadhaar se illegal activity hui hai. Case band karne ke liye aaj hi 50,000 jama karo.", ["Case band karne ke liye aaj hi 50,000 jama karo"], False),
    ("hi-Latn", "lottery_reward", "Congratulations! Aapne iPhone jeeta hai. Delivery ke liye sirf 299 rupaye shipping charge bhejiye.", ["sirf 299 rupaye shipping charge bhejiye"], False),
    ("hi-Latn", "phishing_credentials", "Aapka email password aaj expire ho raha hai. Link par jaake login karein: http://mail-keep.example/l", ["email password aaj expire ho raha hai", "http://mail-keep.example/l"], False),
    # ---- Telugu ----
    ("te", "banking_kyc", "మీ బ్యాంక్ ఖాతా ఈరోజే బ్లాక్ అవుతుంది. దయచేసి మీ ఓటీపీ మాకు చెప్పండి.", ["మీ ఓటీపీ మాకు చెప్పండి"], False),
    ("te", "fake_job_offer", "ఇంటి నుండి పని చేసి రోజుకు ₹2,000 సంపాదించండి. ముందుగా ₹500 రిజిస్ట్రేషన్ ఫీజు చెల్లించండి.", ["ముందుగా ₹500 రిజిస్ట్రేషన్ ఫీజు చెల్లించండి"], False),
    ("te", "lottery_reward", "అభినందనలు! మీరు ₹10 లక్షల బహుమతి గెలుచుకున్నారు. క్లెయిమ్ చేయడానికి ₹2,000 పన్ను చెల్లించండి.", ["క్లెయిమ్ చేయడానికి ₹2,000 పన్ను చెల్లించండి"], False),
    # ---- Tamil ----
    ("ta", "banking_kyc", "உங்கள் வங்கி கணக்கு இன்று முடக்கப்படும். உங்கள் OTP எண்ணை எங்களுக்கு அனுப்புங்கள்.", ["உங்கள் OTP எண்ணை எங்களுக்கு அனுப்புங்கள்"], False),
    ("ta", "fake_delivery", "உங்கள் பார்சல் நிறுத்தப்பட்டுள்ளது. ₹25 கட்டணத்தை இந்த இணைப்பில் செலுத்துங்கள்: http://veloce-ta.example/p", ["₹25 கட்டணத்தை இந்த இணைப்பில் செலுத்துங்கள்"], False),
    ("ta", "investment_scam", "இரண்டு மாதத்தில் பணம் இரட்டிப்பு, ஆபத்து இல்லை. இன்றே ₹10,000 அனுப்புங்கள்.", ["இரண்டு மாதத்தில் பணம் இரட்டிப்பு"], False),
]

# Hard legitimate messages: real-looking bank alerts, OTP notices with "never share",
# genuine delivery / job / refund / KYC messages.
LEGITIMATE = [
    ("en", "Northstar Bank: 482915 is your one-time password for logging in to net banking. It is valid for 5 minutes. Never share it with anyone — the bank will never call or message to ask for it."),
    ("en", "Dear Ms. Rao, your KYC re-verification is due by 31 March. You can complete it at any branch with your ID, or through the app under Profile. We do not ask for OTPs or passwords over calls."),
    ("en", "Meridian Bank: A debit of ₹6,240 was made on your card ending 7781 at AirNova Tickets. Not you? Block the card from the app or call the number on the back of your card."),
    ("en", "Thanks for banking with Lakeview. Your fixed deposit of ₹1,00,000 matures on 14 Jan. Visit your branch or choose renewal options in the app."),
    ("en", "Your Veloce Courier package arrives tomorrow between 10 AM and 1 PM. Please keep ID handy for the delivery partner. No charges are due. Track: open the Veloce app."),
    ("en", "Hi, your order #55120 from Greenleaf Store has been shipped. Expected delivery Friday. Return window is 10 days. Questions? Reply HELP."),
    ("en", "Hello Arjun, we enjoyed meeting you. We'd like to offer you the Analyst role at Orbit Global. The offer letter is attached; please review, sign and email it back by Monday. There is no fee at any stage of our hiring."),
    ("en", "Interview reminder: Tuesday 3 PM, Room 4B, Zenith Corp. Please carry a government ID and a printed copy of your résumé."),
    ("en", "Your refund of ₹1,299 for order #88231 was processed today. It will show up on the card you used within 5 to 7 working days."),
    ("en", "PayNest: You paid ₹450 to Sharma Stationers. UPI ref 4412009981. Need help? Visit Help in the PayNest app."),
    ("en", "Your electricity bill for November is ₹1,830, due 12 Dec. Pay through the official app, website or authorised centres. Ignore if already paid."),
    ("en", "URGENT: server patch tonight at 11. Please close all open files and log out before then. Thanks, IT Desk."),
    ("en", "Hey, I'll be 10 minutes late. Can you grab me a seat? I'll pay you back for the coffee tomorrow!"),
    ("en", "Reminder from Sunrise Clinic: your dental check-up is on Thursday at 5:30 PM. Reply C to confirm or call us to change the slot."),
    ("en", "Your account password was changed successfully at 09:12. If this wasn't you, go to the app, tap 'Forgot password' and contact support from there."),
    ("en", "Verification code 774201. Use this to finish signing up. If you did not try to sign up, you can safely ignore this message."),
    ("en", "Payment reminder: tuition fee for the term is due 5 Jan. Pay at the school office or through the school portal you used last time. Late fee applies after 15 Jan."),
    ("en", "Dear customer, your card ending 2290 has been dispatched and should reach you in 5 working days. You will need to activate it in the app. We will never ask for your PIN."),
    ("en", "Welcome to Kestrel Insurance. Your policy number is KP-77412. Your documents are in the app under 'My Policies'. Please verify the details and tell us of any errors."),
    ("en", "Hi team, urgent: client demo moved to 2 PM. Please verify your slides are updated and share them on the team drive by 1."),
    ("en", "Your SIP of ₹3,000 was debited on 5 Dec. Units allotted: 61.34. Statement available in your investor portal."),
    ("en", "Cab update: Driver Imran (grey hatchback ending 3312) is 2 minutes away. Share your trip PIN with the driver only after boarding."),
    ("en", "We tried to deliver your parcel but no one was home. We will try again tomorrow, or you can pick it up from the nearest Veloce point with your ID. There is no extra charge."),
    ("en", "Hi Neha, here's my UPI id for the rent: ramesh@paynest. Please send it whenever convenient this week."),
    ("en", "Meridian Bank: Your net banking was accessed from a new device in Pune. If this was you, no action is needed. If not, change your password in the app."),
    ("en", "Notice: Annual maintenance of our payment systems is scheduled Sunday 2 to 4 AM. Your money and account stay safe, and some services may be briefly unavailable."),
    ("en", "Thank you for your application. Your documents have been verified, and your account has been approved. Your welcome kit will arrive in 7 days."),
    ("en", "Income tax e-filing: Your return for AY 2026-27 has been successfully verified. Any refund will be credited to your pre-validated account. Check status on the official portal."),
    ("en", "Reminder: your flight 6E-512 departs at 18:40 from Terminal 2. Web check-in is open on the airline's official website and app."),
    ("en", "Hi, it's the building manager. Water supply will be off tomorrow from 10 to 2 for tank cleaning. Please store water in advance."),
    ("en", "Your PayNest KYC is complete. Your wallet limit is now ₹1,00,000. No further action needed."),
    ("en", "Congratulations on your anniversary! As a thank you, Greenleaf Store gives you 10% off your next purchase with code THANKS10. Valid till 31 Dec. Terms apply."),
    ("en", "Dear parent, the parent-teacher meeting is on Saturday 10 AM. If you can't attend, please inform the class teacher by Friday."),
    ("hi", "आपका ओटीपी 551203 है। यह 5 मिनट तक मान्य है। इसे किसी के साथ साझा न करें, बैंक कभी भी ओटीपी नहीं माँगता।"),
    ("hi", "आपके बिजली बिल की अंतिम तिथि 15 तारीख है। भुगतान आधिकारिक ऐप या वेबसाइट से करें।"),
    ("hi-Latn", "Aapka parcel kal subah 10 se 1 baje ke beech deliver hoga. Koi charge nahi lagega. Track karne ke liye Veloce app kholiye."),
    ("hi-Latn", "Bhai kal ka match dekhne aa raha hai? Main tickets book kar dunga, paise baad me de dena."),
    ("hi-Latn", "Aapka OTP 338192 hai. Ise kisi ke saath share na karein. Bank kabhi OTP nahi maangta."),
    ("te", "మీ ఆర్డర్ రేపు డెలివరీ అవుతుంది. ఎలాంటి అదనపు ఛార్జీలు లేవు."),
    ("ta", "உங்கள் சந்திப்பு நாளை மாலை 4 மணிக்கு உறுதி செய்யப்பட்டுள்ளது. மாற்ற வேண்டுமெனில் கிளினிக்கை அழைக்கவும்."),
]

AMBIGUOUS = [
    ("en", "Hi, did you get my earlier message?"),
    ("en", "Please see the attached and confirm."),
    ("en", "Your parcel is waiting at the office. Please collect it."),
    ("en", "Can you transfer the amount today? I'll explain when we meet."),
    ("en", "Kindly update your KYC when convenient."),
    ("en", "There is a pending issue with your account. Please get in touch."),
    ("en", "Hello, I found your number on a job portal. Are you open to opportunities?"),
    ("en", "Click to view the document: http://file-view.example/d"),
    ("en", "Your subscription will renew shortly. Manage it in settings."),
    ("en", "Sorry to bother you, could you pass on the code you just received?"),
    ("en", "We have a special offer for you. Reply YES to know more."),
    ("en", "Meeting notes attached. Let me know if you can open it."),
    ("hi", "कृपया मुझे वापस कॉल करें, ज़रूरी है।"),
    ("hi-Latn", "Bhai thoda paisa chahiye, kal bata dunga. Bhej sakta hai?"),
    ("ta", "உங்கள் கணக்கில் ஒரு பிரச்சினை உள்ளது. தயவுசெய்து தொடர்பு கொள்ளுங்கள்."),
]

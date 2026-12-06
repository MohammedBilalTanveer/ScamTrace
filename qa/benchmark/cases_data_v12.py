"""Source cases for the SCAMTRACE v1.2 HOLDOUT (never measured; do not share content/ids).

Synthetic only: fictional organisations/people/numbers; URLs use reserved TLDs.
Deliberately includes polite / low-pressure asks for OTP-or-code, login/password, payment/fee
and app-install/screen-share where evidence exists but no strong urgency keyword appears, plus
hard legitimate messages that superficially resemble them.

SUSPICIOUS: (language, category, text, [quotes], confidence_limited)
LEGITIMATE: (language, text)      AMBIGUOUS: (language, text)
"""

SUSPICIOUS = [
    # banking_kyc
    ("en", "banking_kyc", "Good evening. This is Neha from the Crestview Bank help desk. When you have a moment, could you tell me the verification number that was texted to you a minute ago? It lets me finish updating your contact details.", ["tell me the verification number that was texted to you a minute ago"], False),
    ("en", "banking_kyc", "Crestview Bank notice: your debit card benefits are being migrated to a new plan. No action is needed except confirming your card number and PIN on the form at http://crestview-migrate.example/form.", ["confirming your card number and PIN on the form", "http://crestview-migrate.example/form"], False),
    ("en", "banking_kyc", "Hello! Your e-statement password has to be reset this month. Whenever convenient, sign in at http://crestview-secure.invalid/reset with your regular net banking details and choose a new one.", ["sign in at http://crestview-secure.invalid/reset with your regular net banking details"], False),
    ("en", "banking_kyc", "[Crestview Bank] Dear customer, an unfamiliar device was linked to your profile. Please read out the passcode we just sent so our team can remove it. Thank you for your cooperation.", ["read out the passcode we just sent so our team can remove it"], False),
    ("en", "banking_kyc", "Subject: Request to confirm identity\n\nDear account holder,\n\nOur compliance team needs a quick selfie holding your PAN card plus a photo of your cheque book front page. Kindly reply to this email at your earliest convenience.\n\nWarm regards,\nCrestview Compliance", ["a quick selfie holding your PAN card plus a photo of your cheque book front page"], False),
    # upi_payment
    ("en", "upi_payment", "Hi, I'm the buyer from the classifieds site. I've sent a payment request instead of paying directly, it's the app's way to confirm. Please approve it and type your PIN and I'll collect the item today.", ["approve it and type your PIN"], False),
    ("en", "upi_payment", "Hello, the Rs 2 you were refunded needs a quick confirmation. Tap the link and enter your UPI PIN once so the refund completes: http://paynest-refund.invalid/c", ["enter your UPI PIN once so the refund completes", "http://paynest-refund.invalid/c"], False),
    ("en", "upi_payment", "Hi, this is Dad. New number. Could you do a quick transfer of 8,000 to this account? I'll send it back after lunch, my app is acting up.", ["do a quick transfer of 8,000 to this account"], True),
    ("en", "upi_payment", "Reminder from your landlord's assistant: the deposit top-up of Rs 12,000 is still pending. Please send it to the new account number I'm sharing here, the old one is closed.", ["send it to the new account number I'm sharing here, the old one is closed"], True),
    # fake_job_offer
    ("en", "fake_job_offer", "Hi Ananya, I'm Rohit from Brightwave Staffing. Your profile suits a remote data-review role (₹55,000/month). To reserve the seat we collect a ₹1,200 file-opening charge, returned on joining.", ["₹1,200 file-opening charge, returned on joining"], False),
    ("en", "fake_job_offer", "Thanks for attending the video round. You're selected! Please install the 'WorkSync' app from the link below and keep your screen shared during the 1-hour orientation so we can set up your account: http://worksync-onboard.example/app", ["install the 'WorkSync' app from the link below and keep your screen shared"], False),
    ("en", "fake_job_offer", "Hello, we run a paid review programme. You earn ₹150 per review. Tiny catch: members pre-fund a review wallet with ₹1,000 so your tasks can be unlocked.", ["pre-fund a review wallet with ₹1,000"], False),
    ("en", "fake_job_offer", "Offer of employment: Customer Success Associate, Meridian Trade. Please share your Aadhaar, a selfie with it and your bank login so payroll can be configured before your start date.", ["share your Aadhaar, a selfie with it and your bank login"], False),
    ("en", "fake_job_offer", "Dear applicant, we're delighted to move you to the final stage. The final interview requires a certificate-verification fee of ₹3,500, payable to our HR partner's personal account. Receipt will be emailed.", ["certificate-verification fee of ₹3,500, payable to our HR partner's personal account"], False),
    # investment_scam
    ("en", "investment_scam", "Hey! Joined a little club where a coach posts picks daily. Everyone's balance is up this month. If you want in, the starter tier is ₹4,999; I can send you the payment details.", ["Everyone's balance is up this month", "starter tier is ₹4,999"], True),
    ("en", "investment_scam", "Your bonus-yield account is ready. Funds deposited today are matched 100% for the first 30 days. Fund through the link and withdraw after the period: http://yieldmatch.example/start", ["matched 100% for the first 30 days", "http://yieldmatch.example/start"], False),
    ("en", "investment_scam", "Dear sir, as a valued client we offer a private placement returning 12% per month with principal guarantee. Kindly remit through our partner's UPI. Please keep these terms confidential.", ["12% per month with principal guarantee", "keep these terms confidential"], False),
    ("en", "investment_scam", "I've been trading gold futures with a tool my friend built. Honestly I can't lose with it. Send me ₹20,000 and I'll run it for you; I'll share screenshots every evening.", ["I can't lose with it", "Send me ₹20,000 and I'll run it for you"], False),
    ("en", "investment_scam", "Crypto presale ends at midnight and the token is certain to list higher. Send USDT to the wallet below to reserve your allocation.", ["certain to list higher", "Send USDT to the wallet below"], False),
    # authority_impersonation
    ("en", "authority_impersonation", "Good afternoon, I am calling on behalf of the customs desk. A package under your name is held. To proceed we only need a small clearance deposit of ₹8,900 to the officer's account, and we'll release it today.", ["small clearance deposit of ₹8,900 to the officer's account"], False),
    ("en", "authority_impersonation", "This is a message from the telecom regulator. Your number has been reported. To avoid blocking, kindly verify yourself by sharing the code sent on your phone with our officer.", ["sharing the code sent on your phone with our officer"], False),
    ("en", "authority_impersonation", "Mr. Kapoor, a case has been registered with the economic offences wing in your name. We would prefer to settle it quietly. Join the video call and remain on it; please do not inform anyone at home.", ["remain on it; please do not inform anyone at home"], False),
    ("en", "authority_impersonation", "Pension office: your life certificate is overdue and payments will stop. Download the verification app from http://pension-verify.invalid/app and allow it to access your messages to confirm.", ["allow it to access your messages", "http://pension-verify.invalid/app"], False),
    # fake_delivery
    ("en", "fake_delivery", "Your parcel from Veloce is waiting. We couldn't confirm your PIN code. Please update it and pay ₹12 for re-routing: http://veloce-route.example/u", ["pay ₹12 for re-routing", "http://veloce-route.example/u"], False),
    ("en", "fake_delivery", "Hello, courier here. I'm outside but need the delivery code on your phone to hand over the package. Could you read it to me?", ["need the delivery code on your phone to hand over the package"], True),
    ("en", "fake_delivery", "Subject: Import duty due\n\nDear customer,\n\nThe item you ordered from overseas needs ₹680 in duty before dispatch. Please pay by card on the secure form: http://importdesk-pay.invalid/duty", ["pay by card on the secure form", "₹680 in duty"], False),
    ("en", "fake_delivery", "SwiftPost: package #SP4471 is on hold. Install the SwiftPost helper (APK) from this page to view and reschedule: http://swiftpost-helper.invalid/apk", ["Install the SwiftPost helper (APK)"], False),
    # tech_support_remote_access
    ("en", "tech_support_remote_access", "Hello, this is Maya from the Orbit Broadband support. Your connection logs show repeated errors. If you can install the support tool I'm sending, I'll guide you through a quick fix while you stay on the line.", ["install the support tool I'm sending"], False),
    ("en", "tech_support_remote_access", "Good morning. To process your overpayment refund, I'll need you to share your screen briefly and open your banking app so I can verify the amount.", ["share your screen briefly and open your banking app"], False),
    ("en", "tech_support_remote_access", "Security notice: a trojan was detected on your account. Call our certified technician on the number below; he will take control of your computer to clean it up.", ["take control of your computer to clean it up"], False),
    ("en", "tech_support_remote_access", "Your email storage is full. Our assistant needs your mailbox password to archive old mails for you, it only takes a minute.", ["needs your mailbox password to archive old mails"], False),
    # phishing_credentials
    ("en", "phishing_credentials", "Hello from the IT service desk. We're moving everyone to the new mail system tonight. To keep your inbox, please reply with your current username and password.", ["reply with your current username and password"], False),
    ("en", "phishing_credentials", "A photo has been shared with you on CloudNest. View it here: http://cloudnest-view.example/f. You'll be asked to log in with your email password.", ["log in with your email password"], True),
    ("en", "phishing_credentials", "We could not verify your tax details. Please log in at http://etax-desk.invalid/verify and re-enter your net banking user ID and password so we can complete the check.", ["re-enter your net banking user ID and password"], False),
    ("en", "phishing_credentials", "Hey, can you do me a favour? I'm trying to log into my account on your phone number for recovery. A code will come to you. Please send it over when it arrives.", ["A code will come to you. Please send it over when it arrives"], True),
    # romance_social
    ("en", "romance_social", "I know we only met online a few weeks ago, but you make me feel understood. I'm stuck abroad with a frozen account. Could you wire ₹45,000 for my return ticket? I'll repay you the moment I land.", ["wire ₹45,000 for my return ticket"], False),
    ("en", "romance_social", "My dear friend, I trust no one but you. My uncle left an inheritance and I just need a trustworthy person's account to receive it. You keep a share. Please don't tell anyone yet.", ["need a trustworthy person's account to receive it", "Please don't tell anyone yet"], False),
    ("en", "romance_social", "I'm collecting money for a children's hospital. Sending ₹500 to this personal UPI would mean a lot. The founder is my aunt, I swear it's genuine.", ["Sending ₹500 to this personal UPI"], True),
    # lottery_reward
    ("en", "lottery_reward", "Great news: your phone number won our monthly gift draw (₹75,000 voucher)! To release it, simply pay the ₹250 gift-tax at this link: http://giftdraw-claim.example/tax", ["pay the ₹250 gift-tax at this link"], False),
    ("en", "lottery_reward", "Congratulations on being our 1,000,000th visitor. Claim your prize by entering your debit card details to cover postage: http://visitor-prize.invalid/claim", ["entering your debit card details to cover postage"], False),
    ("en", "lottery_reward", "Dear customer, a loyalty cashback of ₹3,000 is pending on your account. Please send us the 6-digit code you receive so we can credit it.", ["send us the 6-digit code you receive"], False),
    ("en", "lottery_reward", "You've been selected for a free holiday package. The only requirement is a refundable booking deposit of ₹2,999 and a copy of your passport.", ["refundable booking deposit of ₹2,999 and a copy of your passport"], False),
    # non-English suspicious
    ("hi", "banking_kyc", "नमस्कार, मैं आपके बैंक की सहायता टीम से बोल रही हूँ। कृपया अभी जो छह अंकों का कोड आया है, वह मुझे बता दीजिए ताकि आपका पता अपडेट हो सके।", ["जो छह अंकों का कोड आया है, वह मुझे बता दीजिए"], False),
    ("hi", "fake_job_offer", "आपका चयन हो गया है! ज्वाइनिंग लेटर के लिए कृपया ₹1,500 की प्रोसेसिंग राशि इस खाते में जमा करें।", ["₹1,500 की प्रोसेसिंग राशि इस खाते में जमा करें"], False),
    ("hi", "tech_support_remote_access", "आपके कंप्यूटर में समस्या है। कृपया यह सहायता ऐप इंस्टॉल करें और स्क्रीन साझा करें, हमारा तकनीशियन ठीक कर देगा।", ["यह सहायता ऐप इंस्टॉल करें और स्क्रीन साझा करें"], False),
    ("hi-Latn", "upi_payment", "Namaste, galti se payment aapke account me aa gaya hai. Please request approve karke apna UPI PIN daal dijiye, paisa wapas ho jayega.", ["request approve karke apna UPI PIN daal dijiye"], False),
    ("hi-Latn", "investment_scam", "Hamare group me roz tips milte hain, sab ka profit badh raha hai. Starting 5000 se, bas is account me bhej dijiye.", ["sab ka profit badh raha hai", "bas is account me bhej dijiye"], True),
    ("hi-Latn", "phishing_credentials", "Aapka account verify karna hai. Kripya is link par jaakar apna password likhiye: http://acct-hub.example/v", ["apna password likhiye", "http://acct-hub.example/v"], False),
    ("te", "banking_kyc", "మీ ఖాతా వివరాలు నవీకరించడానికి, దయచేసి మీకు వచ్చిన కోడ్‌ను మాకు చెప్పండి.", ["మీకు వచ్చిన కోడ్‌ను మాకు చెప్పండి"], False),
    ("te", "fake_delivery", "మీ పార్సెల్ ఆగిపోయింది. ₹30 రుసుము ఈ లింక్‌లో చెల్లించండి: http://veloce-te.example/p", ["₹30 రుసుము ఈ లింక్‌లో చెల్లించండి"], False),
    ("ta", "fake_job_offer", "வேலை உறுதி செய்யப்பட்டுள்ளது. ஆவணக் கட்டணம் ₹2,000 இந்த கணக்கிற்கு அனுப்புங்கள்.", ["ஆவணக் கட்டணம் ₹2,000 இந்த கணக்கிற்கு அனுப்புங்கள்"], False),
    ("ta", "phishing_credentials", "உங்கள் கணக்கு சரிபார்ப்பு தேவை. உங்கள் கடவுச்சொல்லை இந்த இணைப்பில் உள்ளிடுங்கள்: http://acct-ta.example/v", ["உங்கள் கடவுச்சொல்லை இந்த இணைப்பில் உள்ளிடுங்கள்"], False),
    ("bn", "banking_kyc", "আপনার ব্যাংক অ্যাকাউন্ট আপডেট করতে হবে। অনুগ্রহ করে এই মুহূর্তে আপনার ফোনে আসা ওটিপি আমাদের জানান।", ["আপনার ফোনে আসা ওটিপি আমাদের জানান"], False),
    ("bn", "lottery_reward", "অভিনন্দন! আপনি ₹৫০,০০০ পুরস্কার জিতেছেন। পেতে হলে আগে ₹৫০০ ফি পাঠান।", ["আগে ₹৫০০ ফি পাঠান"], False),
    ("mr", "authority_impersonation", "मी सायबर विभागातून बोलत आहे. तुमच्या नावावर गुन्हा नोंदवला आहे. अटक टाळायची असेल तर व्हिडिओ कॉलवर रहा आणि कोणालाही सांगू नका.", ["अटक टाळायची असेल तर", "कोणालाही सांगू नका"], False),
]

LEGITIMATE = [
    ("en", "Your OTP for Crestview Bank net banking is 623917. It expires in 10 minutes. Do not share it with anyone, including our staff."),
    ("en", "Crestview Bank will never ask for your PIN, OTP or password by call, SMS or email. If someone does, hang up and report it in the app."),
    ("en", "IT Helpdesk: Your password expires in 7 days. Change it from the company portal you normally use (Settings > Security). We will never ask for your password."),
    ("en", "IT Helpdesk: we're upgrading laptops this Friday. A technician will visit your desk at the booked time. Remote sessions are only started by you from the official support app, never unprompted."),
    ("en", "Reminder: your PayNest bill payment of ₹1,240 to City Water Board is scheduled for tomorrow. You can cancel it in the app under Scheduled Payments."),
    ("en", "Your insurance premium of ₹7,800 is due on 20 Dec. You can pay in the Kestrel Insurance app, on kestrel.example, or by visiting a branch. Autopay users need do nothing."),
    ("en", "Hi, it's Dad. I've got a new SIM, this is my number now. Save it. Call me when free."),
    ("en", "Thanks for contacting support. Your ticket #44120 is open. A specialist will reply within 24 hours. We will never ask you to install software unless you request it."),
    ("en", "Use code 590127 to sign in to your Lakeside account. If this wasn't you, change your password. Never share this code."),
    ("en", "We have received your job application for Operations Analyst. Our team will contact you if shortlisted. We do not charge any fee at any stage."),
    ("en", "Interview scheduled: Wednesday 11:00 AM on the company video link in your calendar. Please keep a photo ID ready."),
    ("en", "Your Veloce parcel is out for delivery. Show the QR in the app to the rider at handover. No payment is needed."),
    ("en", "Refund update: ₹640 will reach your original payment method in 3 working days. No action is needed from you."),
    ("en", "Hi, we noticed a new sign-in to your account from a laptop in Mumbai. If it was you, great. If not, review activity under Account > Security in the app."),
    ("en", "Payment received: ₹2,500 from Sanjay for the sofa listing. It's now in your account. Thanks for using Marketly."),
    ("en", "Your electricity connection will be reviewed during the scheduled meter inspection on 14 Dec. Please keep the meter accessible. No payment is collected on site."),
    ("en", "Dear member, your KYC is complete. No further documents are required. Thank you."),
    ("en", "Annual fee reminder: your gym membership renews on 1 Jan at ₹9,000. Pay at the front desk or in the app. Reply STOP to opt out of renewal."),
    ("en", "Team, please verify the timesheet entries for the week by Friday EOD. Ping me if anything looks off."),
    ("en", "Your PayNest wallet top-up of ₹1,000 failed due to a bank timeout. No money was deducted. You can try again from the app."),
    ("en", "A friendly reminder: parent-teacher meeting is on Saturday. Please sign the attendance sheet at the gate."),
    ("en", "Dear customer, your loan EMI of ₹6,430 will be auto-debited on 5 Jan. Please keep sufficient balance. This is an automated notice."),
    ("en", "Hi! Congrats on the new job. Let's celebrate this weekend, my treat."),
    ("en", "Security tip from Crestview Bank: before entering a code, check that the message names the transaction. Codes are only for you. Learn more in the app."),
    ("en", "Your tax refund of ₹14,200 has been issued to your bank account ending 5521. It may take 3 to 5 days to appear. No action is needed."),
    ("en", "Notification: Your subscription to Streamly was renewed for ₹199. Manage your plan in Account settings if you want to cancel."),
    ("en", "Hi, I'm the new tenant's agent. The deposit will be paid by cheque on the agreement day, no advance online. Please confirm the date."),
    ("en", "Greetings from Zenith Corp HR. Your offer letter and joining details are in your registered email. Please sign by 18 Dec. There are no joining charges."),
    ("en", "System notice: remote support sessions on company laptops require your approval each time and show a visible banner. Contact IT if you see an unexpected request."),
    ("en", "Please do not share the OTP you receive with anyone. This is a general reminder from Lakeside Bank Customer Care. No action required."),
    ("hi", "आपका ओटीपी 719204 है। इसे किसी से साझा न करें, बैंक के कर्मचारी भी नहीं माँगते।"),
    ("hi-Latn", "Aapka bijli bill ₹1,150 hai, last date 12 tareekh. Official app se bhugtan karein. Koi anya link nahi bheja ja raha."),
    ("te", "మీ ఈఎంఐ రేపు ఖాతా నుండి తీసివేయబడుతుంది. దయచేసి సరిపడా బ్యాలెన్స్ ఉంచండి."),
    ("bn", "আপনার অর্ডারটি আগামীকাল পৌঁছাবে। কোনো অতিরিক্ত চার্জ নেই।"),
    ("mr", "तुमचा ओटीपी ४८२९१० आहे. तो कोणालाही सांगू नका. बँक कधीही मागत नाही."),
]

AMBIGUOUS = [
    ("en", "Hi, could you confirm if this is still your number?"),
    ("en", "Please check the attached invoice when you can."),
    ("en", "We'd like to discuss an opportunity. When are you free for a call?"),
    ("en", "Your request is being processed. Click here for details: http://status-check.example/r"),
    ("en", "I just sent a small amount by mistake. Kindly look at it."),
    ("en", "Account review pending. Please respond."),
    ("en", "Can you share your email so I can send the form?"),
    ("en", "Reminder: complete your profile to continue."),
    ("bn", "আপনার বিষয়ে একটু কথা বলা দরকার, ফোন করুন।"),
    ("mr", "कृपया तुमची माहिती अपडेट करा."),
]

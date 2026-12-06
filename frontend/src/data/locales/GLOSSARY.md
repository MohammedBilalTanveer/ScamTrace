# Localisation glossary (Hindi `hi`, Kannada `kn`)

> **Status: AI-drafted. Not reviewed by native speakers.** Every locale file sets
> `reviewed: false`. Before any locale is labelled as reviewed, a fluent native speaker of each
> language must check the whole text for accuracy, tone and regional naturalness. Ideally that
> includes testing with elderly and first-time smartphone users.

## Principles

- Use plain, respectful, everyday language (Hindi uses `आप`; Kannada uses the polite plural
  `ನೀವು`). Avoid heavy Sanskritised or legal vocabulary when a common word exists.
- Keep English terms that Indians actually use day to day, written in Latin script: **OTP, UPI,
  KYC, PIN, CVV, ID, SMS, CV, Wi-Fi, WhatsApp**. Common loanwords such as app, link, password,
  login and screenshot are written in the native script (`ऐप`, `लिंक`, `पासवर्ड` /
  `ಆ್ಯಪ್`, `ಲಿಂಕ್`, `ಪಾಸ್‌ವರ್ಡ್`).
- Fictional brand and person names (Northfield Bank, SwiftDrop, Brightline Careers, Hartwell,
  Riya, Sam), amounts, fake numbers (`555-0100`, `+00 55501 23456`), and `.example` / `.invalid`
  URLs, domains and emails stay exactly as in the English source. Digits stay as Western Arabic
  numerals (0-9), which is common in both languages on phones.
- Reply keywords inside the fictional messages (`YES`, `STOP`, `C`) stay in English, as they
  would in a real SMS.

## Key terms

| English            | Hindi (`hi`)                                                     | Kannada (`kn`)                                | Notes                                                                                      |
| ------------------ | ---------------------------------------------------------------- | --------------------------------------------- | ------------------------------------------------------------------------------------------ |
| OTP                | OTP                                                              | OTP                                           | Universally used as is.                                                                    |
| UPI                | UPI                                                              | UPI                                           | Universally used as is.                                                                    |
| KYC                | KYC                                                              | KYC                                           | Universally used as is.                                                                    |
| phishing           | फ़िशिंग (नकली लिंक या संदेश से धोखा)                                   | ಫಿಶಿಂಗ್ (ನಕಲಿ ಲಿಂಕ್ ಅಥವಾ ಸಂದೇಶದ ಮೂಲಕ ವಂಚನೆ)          | Explain in brackets the first time; the current content describes it instead of naming it. |
| impersonation      | नकली पहचान / किसी और का रूप धरकर धोखा; ढोंग (`अधिकारी होने का ढोंग`) | ಸೋಗು / ಸೋಗು ಹಾಕುವುದು (`ಅಧಿಕಾರಿಯಂತೆ ಸೋಗು`)        | Stage title "Impersonation": `नकली पहचान` / `ಸೋಗು ಹಾಕುವುದು`.                               |
| suspicious         | संदिग्ध                                                            | ಅನುಮಾನಾಸ್ಪದ                                    | Also `शक` / `ಅನುಮಾನ` for "doubt".                                                          |
| report (verb)      | शिकायत करें; रिपोर्ट करें (in-app "report" buttons)                   | ದೂರು ನೀಡಿ; ರಿಪೋರ್ಟ್ ಮಾಡಿ (in-app "report" buttons) | `शिकायत` / `ದೂರು` for official complaints; the loanword for app or spam reporting.         |
| evidence           | सबूत                                                              | ಸಾಕ್ಷ್ಯ                                         | "Preserve evidence": `सबूत संभाल कर रखें` / `ಸಾಕ್ಷ್ಯಗಳನ್ನು ಉಳಿಸಿಡಿ`.                                 |
| confidence         | भरोसे का स्तर                                                      | ಖಚಿತತೆಯ ಮಟ್ಟ                                     | For analysis confidence (low/medium/high). Not used in this content set yet.               |
| indicator score    | संकेत स्कोर                                                         | ಸೂಚಕ ಸ್ಕೋರ್                                     | Not used in this content set yet.                                                          |
| social engineering | बातों में फँसाकर धोखा (सोशल इंजीनियरिंग)                               | ಮಾತಿನಿಂದ ಮರುಳು ಮಾಡುವ ವಂಚನೆ (ಸೋಶಿಯಲ್ ಇಂಜಿನಿಯರಿಂಗ್)      | Clue category enum stays `social_engineering`; only the label would be translated.         |

## Other recurring terms

| English                  | Hindi                   | Kannada        |
| ------------------------ | ----------------------- | -------------- |
| scam / fraud             | धोखा / धोखाधड़ी          | ವಂಚನೆ / ಮೋಸ     |
| scammer                  | ठग                      | ವಂಚಕ           |
| official                 | आधिकारिक                | ಅಧಿಕೃತ          |
| fee                      | शुल्क                     | ಶುಲ್ಕ           |
| account                  | खाता                    | ಖಾತೆ            |
| transaction              | लेन-देन                   | ವಹಿವಾಟು         |
| device                   | डिवाइस                  | ಸಾಧನ           |
| two-step verification    | टू-स्टेप वेरिफ़िकेशन          | ಟೂ-ಸ್ಟೆಪ್ ವೆರಿಫಿಕೇಶನ್ |
| remote access            | रिमोट एक्सेस              | ರಿಮೋಟ್ ಆಕ್ಸೆಸ್      |
| urgency                  | जल्दबाज़ी                 | ಆತುರ           |
| lure / pressure (stages) | लालच / दबाव             | ಆಮಿಷ / ಒತ್ತಡ     |
| requested action         | माँगा गया काम            | ಕೇಳಲಾದ ಕೆಲಸ     |
| potential impact         | संभावित नुकसान            | ಸಂಭವನೀಯ ಹಾನಿ    |
| lookalike address        | मिलता-जुलता नकली पता     | ಹೋಲಿಕೆಯ ನಕಲಿ ವಿಳಾಸ |
| refundable               | रिफ़ंडेबल (वापस मिलने वाला) | ರಿಫಂಡ್ ಆಗುವ      |

## Data notes for reviewers

- Scenario JSON keeps every id, enum (`category` of clues, `stage`, `type`, `classification`,
  `difficulty`), tag and version unchanged. Only human-readable text is translated, plus the
  free-text scenario `category` label that is shown in the UI. `language` is set to the locale
  code.
- Each translated clue has `start` / `end` Unicode code-point offsets into its evidence
  `content`. If you edit an evidence `content` or a clue `excerpt`, keep the excerpt an exact
  substring and recompute the offsets. `locales.test.ts` fails if they drift.

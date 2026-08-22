"""Synthetic local training examples for the baseline complaint classifier.

These examples are DEMO / SYNTHETIC DATA. They are not real complaints and do
not contain real personal information. The dataset is intentionally lightweight
so the classifier can train quickly on a normal student laptop without paid APIs
or external downloads.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingExample:
    """One synthetic text example with a target category."""

    text: str
    category: str


INITIAL_CATEGORIES = [
    "Phishing",
    "Financial Fraud",
    "Identity Theft",
    "Account Takeover",
    "Cyberstalking",
    "Online Harassment",
    "Malware",
    "Social Engineering",
    "Fake Website",
    "Data Theft",
]

TRAINING_EXAMPLES: list[TrainingExample] = [
    # Phishing
    TrainingExample(
        "I received an email claiming to be from my bank asking me to verify my account using a link.",
        "Phishing",
    ),
    TrainingExample(
        "A message said my debit card would be blocked unless I clicked a verification URL immediately.",
        "Phishing",
    ),
    TrainingExample(
        "The sender pretended to be a payment wallet and asked for login credentials through a suspicious link.",
        "Phishing",
    ),
    TrainingExample(
        "I got an SMS with a fake KYC update link asking for my banking username and password.",
        "Phishing",
    ),
    TrainingExample(
        "An email asked me to confirm my tax refund details on a page that looked like a government portal.",
        "Phishing",
    ),
    TrainingExample(
        "A courier delivery message contained a short link and requested card details to release a parcel.",
        "Phishing",
    ),
    TrainingExample(
        "The message threatened account suspension and asked me to enter OTP and password on a website.",
        "Phishing",
    ),
    TrainingExample(
        "I received a fake bank alert to validate net banking access through a login link.",
        "Phishing",
    ),
    # Financial Fraud
    TrainingExample(
        "I transferred money after a fake bank message and lost rupees from my account.",
        "Financial Fraud",
    ),
    TrainingExample(
        "The caller promised an investment return and convinced me to send money through UPI.",
        "Financial Fraud",
    ),
    TrainingExample(
        "An online seller took payment for a phone but never delivered the product or refunded the amount.",
        "Financial Fraud",
    ),
    TrainingExample(
        "I lost money after scanning a QR code that the fraudster said was needed to receive a refund.",
        "Financial Fraud",
    ),
    TrainingExample(
        "A loan app collected processing fees and disappeared without issuing any loan.",
        "Financial Fraud",
    ),
    TrainingExample(
        "Someone tricked me into sharing OTP and unauthorized transactions happened from my bank account.",
        "Financial Fraud",
    ),
    TrainingExample(
        "I paid an advance for a rental property listing that turned out to be fake.",
        "Financial Fraud",
    ),
    TrainingExample(
        "The accused asked for multiple UPI transfers for customs clearance and I lost twenty five thousand rupees.",
        "Financial Fraud",
    ),
    TrainingExample(
        "I clicked a fake bank verification URL and transferred ₹25,000 after being misled by the message.",
        "Financial Fraud",
    ),
    # Identity Theft
    TrainingExample(
        "Someone used my identity documents to create a mobile connection without my permission.",
        "Identity Theft",
    ),
    TrainingExample(
        "My PAN card and Aadhaar details were used to open an account that I did not authorize.",
        "Identity Theft",
    ),
    TrainingExample(
        "A person is using my photo and personal details to impersonate me online.",
        "Identity Theft",
    ),
    TrainingExample(
        "My identity proof was misused for loan applications that I never submitted.",
        "Identity Theft",
    ),
    TrainingExample(
        "A fake profile was created using my name, address, and photograph.",
        "Identity Theft",
    ),
    TrainingExample(
        "My personal documents were copied and used for fraudulent registration.",
        "Identity Theft",
    ),
    # Account Takeover
    TrainingExample(
        "My email account password was changed and I can no longer access the mailbox.",
        "Account Takeover",
    ),
    TrainingExample(
        "My social media account was hacked and the attacker is sending messages to my contacts.",
        "Account Takeover",
    ),
    TrainingExample(
        "Someone logged into my online banking account and changed the recovery phone number.",
        "Account Takeover",
    ),
    TrainingExample(
        "My gaming account was taken over after I entered a code on a suspicious page.",
        "Account Takeover",
    ),
    TrainingExample(
        "The attacker enabled two factor authentication on my account and locked me out.",
        "Account Takeover",
    ),
    TrainingExample(
        "Unauthorized login alerts appeared and my account recovery email was modified.",
        "Account Takeover",
    ),
    # Cyberstalking
    TrainingExample(
        "A person repeatedly tracks my online activity and sends threatening private messages every day.",
        "Cyberstalking",
    ),
    TrainingExample(
        "Someone is monitoring my social media posts and following me across multiple platforms.",
        "Cyberstalking",
    ),
    TrainingExample(
        "The accused keeps creating new accounts to contact me after being blocked.",
        "Cyberstalking",
    ),
    TrainingExample(
        "I am receiving persistent unwanted messages and location-related threats online.",
        "Cyberstalking",
    ),
    TrainingExample(
        "A stranger is tracking my digital presence and posting where I go.",
        "Cyberstalking",
    ),
    TrainingExample(
        "Repeated online surveillance and direct threats are making me feel unsafe.",
        "Cyberstalking",
    ),
    # Online Harassment
    TrainingExample(
        "I am being abused and insulted in comments on a social media platform.",
        "Online Harassment",
    ),
    TrainingExample(
        "A group is posting offensive messages and defamatory content about me online.",
        "Online Harassment",
    ),
    TrainingExample(
        "Someone shared morphed images and humiliating posts to harass me.",
        "Online Harassment",
    ),
    TrainingExample(
        "I am receiving abusive direct messages with insults and threats on chat.",
        "Online Harassment",
    ),
    TrainingExample(
        "A fake account is spreading rumors and targeting me with hateful comments.",
        "Online Harassment",
    ),
    TrainingExample(
        "Multiple users are bullying me online and posting degrading content.",
        "Online Harassment",
    ),
    # Malware
    TrainingExample(
        "After installing an attachment my laptop started showing popups and files were encrypted.",
        "Malware",
    ),
    TrainingExample(
        "A downloaded application installed suspicious software and my browser redirects changed.",
        "Malware",
    ),
    TrainingExample(
        "My computer was infected after opening a malicious email attachment.",
        "Malware",
    ),
    TrainingExample(
        "A ransomware note appeared demanding payment to recover locked files.",
        "Malware",
    ),
    TrainingExample(
        "The phone installed unknown apps and started sending messages without permission.",
        "Malware",
    ),
    TrainingExample(
        "Antivirus detected trojan malware after I opened a cracked software installer.",
        "Malware",
    ),
    # Social Engineering
    TrainingExample(
        "A caller pretended to be technical support and convinced me to share remote access.",
        "Social Engineering",
    ),
    TrainingExample(
        "Someone impersonated a company employee and asked me to reveal confidential information.",
        "Social Engineering",
    ),
    TrainingExample(
        "The fraudster used urgency and fear to make me share an OTP over the phone.",
        "Social Engineering",
    ),
    TrainingExample(
        "A person posed as a police officer and pressured me to follow instructions on a call.",
        "Social Engineering",
    ),
    TrainingExample(
        "I was manipulated into installing a screen sharing app by someone claiming to help me.",
        "Social Engineering",
    ),
    TrainingExample(
        "The caller impersonated customer care and persuaded me to disclose account details.",
        "Social Engineering",
    ),
    # Fake Website
    TrainingExample(
        "I found a website that copies a known shopping brand and accepts payments for fake products.",
        "Fake Website",
    ),
    TrainingExample(
        "The domain looks like the official bank website but the spelling is slightly different.",
        "Fake Website",
    ),
    TrainingExample(
        "A fake government service portal is collecting application fees from citizens.",
        "Fake Website",
    ),
    TrainingExample(
        "The website used a similar logo and design to mislead visitors into entering data.",
        "Fake Website",
    ),
    TrainingExample(
        "An imitation ecommerce site is advertising unrealistic discounts and taking orders.",
        "Fake Website",
    ),
    TrainingExample(
        "A cloned payment page was hosted on an unusual domain with copied branding.",
        "Fake Website",
    ),
    # Data Theft
    TrainingExample(
        "Confidential customer records were copied from our system without authorization.",
        "Data Theft",
    ),
    TrainingExample(
        "Sensitive company files were downloaded and shared outside the organization.",
        "Data Theft",
    ),
    TrainingExample(
        "Personal data from our database was leaked on an online forum.",
        "Data Theft",
    ),
    TrainingExample(
        "An employee account was used to export private user information.",
        "Data Theft",
    ),
    TrainingExample(
        "Documents containing financial information were stolen from cloud storage.",
        "Data Theft",
    ),
    TrainingExample(
        "A breach exposed names, phone numbers, emails, and transaction records.",
        "Data Theft",
    ),
]

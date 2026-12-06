import type { Category, ScamType } from '../types/api';

export const categoryLabels: Record<Category, string> = {
  urgency_pressure: 'Urgency pressure',
  fear_or_threat: 'Fear or threat',
  authority_impersonation: 'Authority impersonation',
  brand_impersonation: 'Brand impersonation',
  scarcity_pressure: 'Scarcity pressure',
  unrealistic_reward: 'Unrealistic reward',
  upfront_payment: 'Upfront payment',
  credential_harvesting: 'Asks for login details',
  otp_harvesting: 'Asks for a code (OTP)',
  suspicious_payment_method: 'Suspicious payment method',
  remote_access_request: 'Remote access request',
  secrecy_or_isolation: 'Secrecy or isolation',
  unverified_identity: 'Unverified identity',
  lookalike_domain: 'Lookalike web address',
  suspicious_redirect_or_shortener: 'Shortened or redirecting link',
  malicious_reputation_match: 'Known-bad reputation match',
  unexpected_attachment_or_download: 'Unexpected attachment or download',
  social_engineering: 'Social engineering',
};

export const scamTypeLabels: Record<ScamType, string> = {
  phishing_credentials: 'Phishing for credentials',
  banking_kyc: 'Banking or KYC scam',
  upi_payment: 'UPI or payment scam',
  fake_job_offer: 'Fake job offer',
  investment_scam: 'Investment scam',
  authority_impersonation: 'Authority impersonation',
  fake_delivery: 'Fake delivery',
  tech_support_remote_access: 'Tech support or remote access',
  romance_social: 'Romance or social scam',
  lottery_reward: 'Lottery or reward scam',
  other: 'Other',
  none_detected: 'No scam pattern detected',
};

export const severityLabels = { low: 'Low', medium: 'Medium', high: 'High', critical: 'Critical' };

export const sourceLabels: Record<string, string> = {
  user_text: 'Your text',
  ocr: 'Text read from image',
  email_header: 'Email header',
  email_body: 'Email body',
  url_parser: 'Link structure',
  rule_engine: 'Rule check',
  llm_contextual: 'AI context reading',
  threat_intelligence: 'Reputation service',
};

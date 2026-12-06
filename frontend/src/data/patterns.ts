export interface Pattern {
  id: string;
  title: string;
  tactics: string[];
  example: string;
  protect: string;
}

/** When the curated pattern library was last reviewed (shown as "Last reviewed"). */
export const patternsReviewedAt = '2026-12-06';

/** Curated training examples. Not live telemetry. All content is fictional. */
export const patterns: Pattern[] = [
  {
    id: 'kyc',
    title: 'Bank KYC or account-block alert',
    tactics: ['Fear or threat', 'Urgency', 'Lookalike address', 'Asks for OTP'],
    example:
      'Dear customer, your KYC has expired and your account will be blocked today. Update at examplebank-kyc.example.',
    protect: 'Open your bank’s official app yourself. Banks never ask for your OTP or password.',
  },
  {
    id: 'job',
    title: 'Work-from-home job with a fee',
    tactics: ['Unrealistic reward', 'Upfront payment', 'Unverified recruiter'],
    example: 'Earn 5,000 a day from home. Pay a refundable registration fee to confirm your seat.',
    protect: 'Real employers do not charge fees. Verify the company independently.',
  },
  {
    id: 'delivery',
    title: 'Missed delivery fee',
    tactics: ['Small payment request', 'Urgency', 'Generic message'],
    example:
      'Your parcel is held. Pay a small redelivery fee at courier-fee.invalid within 12 hours.',
    protect: 'Check the order in the shop’s official app or tracking page.',
  },
  {
    id: 'investment',
    title: 'Guaranteed-return investment tip',
    tactics: ['Unrealistic reward', 'Secrecy or isolation', 'Scarcity'],
    example: 'Join our private group. Guaranteed 30% returns a month, limited slots, tell no one.',
    protect: 'No investment is guaranteed. Check registration with the official regulator.',
  },
  {
    id: 'authority',
    title: 'Fake authority or “digital arrest” call',
    tactics: ['Authority impersonation', 'Fear or threat', 'Secrecy or isolation'],
    example:
      'This is an officer. A parcel in your name has illegal items. Stay on this video call and tell no one.',
    protect:
      'Real agencies do not arrest people over video calls or demand payment. Hang up and verify.',
  },
  {
    id: 'remote',
    title: 'Fake support asking for remote access',
    tactics: ['Authority impersonation', 'Remote access request', 'Urgency'],
    example: 'Your device is infected. Install this app so our technician can fix it now.',
    protect: 'Never install remote-access apps for someone who contacted you first.',
  },
];

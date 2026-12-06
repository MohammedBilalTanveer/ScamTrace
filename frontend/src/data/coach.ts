import type { RecommendedAction, SafetyPlan, Situation } from '../types/api';

/**
 * Offline fallback for the Safety Coach. The backend plan (with verified regional resources)
 * is preferred; this keeps critical guidance available if the service is unreachable.
 * No phone numbers or hotlines are listed here on purpose: they must come from the verified
 * resource registry (source + last_verified_at).
 */
export interface SituationOption {
  value: Situation;
  label: string;
}

export const situationOptions: SituationOption[] = [
  { value: 'received_only', label: 'I only received it and did not click' },
  { value: 'clicked_nothing_entered', label: 'I clicked a link but entered nothing' },
  { value: 'entered_password', label: 'I entered a password or login details' },
  { value: 'shared_otp', label: 'I shared an OTP or verification code' },
  { value: 'shared_bank_card_upi', label: 'I shared bank, card or UPI details' },
  { value: 'paid_money', label: 'I sent money' },
  { value: 'installed_app_remote_access', label: 'I installed an app or gave remote access' },
  { value: 'shared_identity_info', label: 'I shared identity documents or personal details' },
  { value: 'unsure', label: "I'm not sure what happened" },
];

const act = (
  priority: RecommendedAction['priority'],
  title: string,
  description: string,
): RecommendedAction => ({ priority, title, description });

const stop = act(
  'now',
  'Stop replying through that channel',
  'Do not reply, call back, or click anything further in the message.',
);
const official = act(
  'next',
  'Use the official app or a website you type yourself',
  'Open your bank or service using its official app or an address you typed or saved earlier, never a link from the message.',
);
const notBlame = 'This is not your fault. Scammers are skilled at making messages look real.';

const base = {
  disclaimer:
    'This is general guidance, not legal or financial advice. Official steps differ by country and service. Recovery of money or accounts cannot be promised.',
  resources: [],
  language: 'en' as const,
  translation_status: 'reviewed' as const,
};

const plans: Record<
  Situation,
  Omit<SafetyPlan, 'situation' | 'resources' | 'disclaimer' | 'language' | 'translation_status'>
> = {
  received_only: {
    urgent_first: 'You are safe so far. Do not click or reply.',
    steps: [
      stop,
      act(
        'next',
        'Check independently',
        'If you think it might be real, contact the organisation through contact details you already trust.',
      ),
      act(
        'later',
        'Report and delete',
        'Use your messaging app’s report option, then delete the message.',
      ),
    ],
    do_not: ['Do not click links or open attachments', 'Do not share codes, passwords or money'],
    preserve_evidence: ['Keep a screenshot of the message before deleting it'],
  },
  clicked_nothing_entered: {
    urgent_first: 'Close the page. Clicking alone rarely causes harm, but stay careful.',
    steps: [
      act(
        'now',
        'Close the tab or app',
        'Do not enter anything on the page or allow notifications or downloads.',
      ),
      act(
        'next',
        'Check your device',
        'If a file downloaded or something asked for permissions, remove it and run your device’s built-in security scan.',
      ),
      act(
        'later',
        'Watch your accounts',
        'Look for unfamiliar sign-ins or transactions over the next few days.',
      ),
    ],
    do_not: [
      'Do not enter any details if the page is still open',
      'Do not install anything it suggests',
    ],
    preserve_evidence: ['Note the message and the time you clicked'],
  },
  entered_password: {
    urgent_first: 'Change that password now from the official app or a site you type yourself.',
    steps: [
      act('now', 'Change the password', 'Use a trusted device. Pick a new, unique password.'),
      act(
        'now',
        'Change it everywhere it was reused',
        'Update any other account that uses the same or a similar password.',
      ),
      act('next', 'Turn on two-step verification', 'Add it on email and banking accounts first.'),
      act(
        'next',
        'Review recent activity',
        'Sign out of other sessions and look for changes you did not make.',
      ),
    ],
    do_not: ['Do not reuse the exposed password', 'Do not use the link in the message to reset it'],
    preserve_evidence: ['Keep the message and the time you entered the details'],
  },
  shared_otp: {
    urgent_first:
      'Contact your bank or the service immediately using its official contact details.',
    steps: [
      act(
        'now',
        'Tell the provider what happened',
        'Ask them to secure the account and stop any pending transactions. Use contact details printed on your card or in the official app.',
      ),
      act(
        'now',
        'Do not share any more codes',
        'A real organisation will never ask you to read out a code.',
      ),
      act(
        'next',
        'Secure the account',
        'Change passwords and check recent transactions and linked devices.',
      ),
      act(
        'next',
        'Report it',
        'Report through your provider and your country’s official reporting service.',
      ),
    ],
    do_not: ['Do not share further codes', 'Do not call numbers given in the suspicious message'],
    preserve_evidence: ['Save the message, the time, and any transaction references'],
  },
  shared_bank_card_upi: {
    urgent_first:
      'Contact your bank now using official contact details and ask to block the card or UPI access.',
    steps: [
      act(
        'now',
        'Block the card or UPI access',
        'Use the official app or the number printed on your card.',
      ),
      act('now', 'Check for transactions you do not recognise', 'Tell the bank about every one.'),
      act('next', 'Change banking passwords and PINs', 'Do this from a trusted device.'),
      act(
        'next',
        'Report it',
        'File a report with your provider and your country’s official reporting service.',
      ),
    ],
    do_not: ['Do not share more details or PINs', 'Do not pay anything to “recover” money'],
    preserve_evidence: ['Keep transaction references, screenshots and the message'],
  },
  paid_money: {
    urgent_first:
      'Tell your bank or payment provider right away. Speed can matter, but recovery is never guaranteed.',
    steps: [
      act(
        'now',
        'Contact your bank or payment app',
        'Report the payment as fraud through official channels and ask what can be done.',
      ),
      act('now', 'Stop paying', 'Do not send more money, even for fees to “release” funds.'),
      act(
        'next',
        'Preserve evidence',
        'Keep receipts, transaction IDs, chats and the recipient details.',
      ),
      act('next', 'Report it officially', 'Use your country’s official reporting service.'),
    ],
    do_not: [
      'Do not send more money',
      'Do not trust anyone offering to recover your money for a fee',
    ],
    preserve_evidence: [
      'Transaction reference numbers, receipts, chat screenshots, recipient details',
    ],
  },
  installed_app_remote_access: {
    urgent_first: 'Disconnect the device from the internet, then get trusted help.',
    steps: [
      act('now', 'Disconnect the device', 'Turn off Wi-Fi and mobile data if practical.'),
      act(
        'now',
        'Use a different, trusted device',
        'Change passwords and contact your bank from that device.',
      ),
      act(
        'next',
        'Remove the app',
        'Uninstall the remote-access app, or ask a trusted technician to check the device.',
      ),
      act(
        'next',
        'Review accounts',
        'Check banking, email and any account you used on the affected device.',
      ),
    ],
    do_not: [
      'Do not log in to banking on the affected device',
      'Do not let the caller stay connected',
    ],
    preserve_evidence: ['Note the app name, the time, and who contacted you'],
  },
  shared_identity_info: {
    urgent_first: 'Protect your accounts and watch for misuse of your identity documents.',
    steps: [
      act('now', 'Secure important accounts', 'Update passwords and enable two-step verification.'),
      act(
        'next',
        'Tell relevant institutions',
        'Contact your bank and the issuer of the document through official channels.',
      ),
      act(
        'next',
        'Watch for misuse',
        'Be wary of new accounts, loans or calls referring to your details.',
      ),
      act('later', 'Report it', 'Use your country’s official reporting service.'),
    ],
    do_not: ['Do not share more documents', 'Do not confirm details to unexpected callers'],
    preserve_evidence: ['Keep a record of what was shared, with whom, and when'],
  },
  unsure: {
    urgent_first: 'Take a breath. Stop interacting, then work out what happened step by step.',
    steps: [
      stop,
      act(
        'next',
        'Review what you did',
        'Did you click, enter details, share a code, pay, or install something? Pick the matching option above.',
      ),
      official,
    ],
    do_not: ['Do not share more information while you are unsure'],
    preserve_evidence: [`Keep the message and write down what you remember. ${notBlame}`],
  },
};

export function offlinePlan(situation: Situation): SafetyPlan {
  return { situation, ...plans[situation], ...base };
}

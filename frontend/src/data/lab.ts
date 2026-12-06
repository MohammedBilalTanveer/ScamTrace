export type LabAnswer = 'suspicious' | 'verify' | 'fine';

export interface LabCard {
  id: string;
  message: string;
  answer: LabAnswer;
  why: string;
}

/** Fictional practice messages. No real organisations, people or links. */
export const labCards: LabCard[] = [
  {
    id: 'l1',
    message:
      'Your Hartwell Bank OTP is 482913. Do not share it with anyone. Hartwell staff never ask for it.',
    answer: 'fine',
    why: 'It gives a code you requested and warns you not to share it. Only worry if you did not just request one, and never read the code out to anyone.',
  },
  {
    id: 'l2',
    message: 'Urgent: your card is blocked. Call 555-0100 now and read us the code we send you.',
    answer: 'suspicious',
    why: 'Urgency, a number in the message, and a request to read out a code are all red flags.',
  },
  {
    id: 'l3',
    message:
      'Hi, this is Sam from the clinic. Your appointment tomorrow at 10 is confirmed. Reply C to cancel.',
    answer: 'verify',
    why: 'It may be real, but if you have no appointment, check using the clinic number you already have. Do not use anything from the message.',
  },
  {
    id: 'l4',
    message:
      'Congratulations! You won a phone. Pay a 99 delivery charge at prize-claim.invalid today.',
    answer: 'suspicious',
    why: 'A prize you did not enter, plus a fee and a deadline, is a classic lottery scam.',
  },
  {
    id: 'l5',
    message:
      'Your electricity bill for this month is ready. View it in the official app or on the website you usually use.',
    answer: 'fine',
    why: 'It sends you to channels you already use and asks for nothing. Still open the app yourself rather than any link.',
  },
];

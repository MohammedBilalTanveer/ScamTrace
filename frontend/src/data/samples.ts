/**
 * Fictional sample cases for the home page preview and "Try SCAMTRACE" strip.
 * They are precomputed: opening one never calls the network or an AI provider, and every
 * surface that shows them labels them as a fictional training example, not a real analysis.
 * Organisations and domains are invented (reserved `.example` domains only).
 */
import type { Category, Confidence, ScamType, Severity, StageName, Verdict } from '../types/api';
import type { IconName } from '../components/ui/Icon';

export type SampleId = 'kyc' | 'job' | 'delivery';
export type SampleFindingId = 'f1' | 'f2' | 'f3' | 'f4';

export interface SampleFinding {
  id: SampleFindingId;
  quote: string;
  category: Category;
  severity: Severity;
  confidence: Confidence;
}

export interface SampleStage {
  stage: StageName;
  findingIds: SampleFindingId[];
  certainty: 'supported' | 'inferred';
}

export interface SampleCase {
  id: SampleId;
  icon: IconName;
  sender: string;
  text: string;
  verdict: Verdict;
  score: number;
  confidence: Confidence;
  scamType: ScamType;
  findings: SampleFinding[];
  stages: SampleStage[];
}

export const sampleCases: SampleCase[] = [
  {
    id: 'kyc',
    icon: 'bank',
    sender: 'NORTHFIELD BANK',
    text: 'Dear customer, your KYC has expired. Your account will be blocked today. Update now at northfield-kyc-update.example and enter the OTP we send to verify.',
    verdict: 'high_risk',
    score: 86,
    confidence: 'high',
    scamType: 'banking_kyc',
    findings: [
      {
        id: 'f1',
        quote: 'Your account will be blocked today',
        category: 'fear_or_threat',
        severity: 'high',
        confidence: 'high',
      },
      {
        id: 'f2',
        quote: 'northfield-kyc-update.example',
        category: 'lookalike_domain',
        severity: 'high',
        confidence: 'medium',
      },
      {
        id: 'f3',
        quote: 'enter the OTP we send',
        category: 'otp_harvesting',
        severity: 'critical',
        confidence: 'high',
      },
      {
        id: 'f4',
        quote: 'your KYC has expired',
        category: 'brand_impersonation',
        severity: 'medium',
        confidence: 'medium',
      },
    ],
    stages: [
      { stage: 'lure', findingIds: ['f4'], certainty: 'supported' },
      { stage: 'pressure', findingIds: ['f1'], certainty: 'supported' },
      { stage: 'requested_action', findingIds: ['f2', 'f3'], certainty: 'supported' },
      { stage: 'potential_impact', findingIds: ['f3'], certainty: 'inferred' },
    ],
  },
  {
    id: 'job',
    icon: 'briefcase',
    sender: 'BrightPath Careers',
    text: 'Hi! HR team here from BrightPath Careers. Earn 5,000 per day working from home, no interview needed. Pay a refundable registration fee of 499 today to confirm your seat. Limited slots!',
    verdict: 'high_risk',
    score: 78,
    confidence: 'medium',
    scamType: 'fake_job_offer',
    findings: [
      {
        id: 'f1',
        quote: 'Earn 5,000 per day working from home',
        category: 'unrealistic_reward',
        severity: 'medium',
        confidence: 'high',
      },
      {
        id: 'f2',
        quote: 'Pay a refundable registration fee of 499',
        category: 'upfront_payment',
        severity: 'high',
        confidence: 'high',
      },
      {
        id: 'f3',
        quote: 'Limited slots!',
        category: 'scarcity_pressure',
        severity: 'medium',
        confidence: 'medium',
      },
      {
        id: 'f4',
        quote: 'HR team here from BrightPath Careers',
        category: 'unverified_identity',
        severity: 'low',
        confidence: 'medium',
      },
    ],
    stages: [
      { stage: 'lure', findingIds: ['f1'], certainty: 'supported' },
      { stage: 'trust_building', findingIds: ['f4'], certainty: 'supported' },
      { stage: 'pressure', findingIds: ['f3'], certainty: 'supported' },
      { stage: 'requested_action', findingIds: ['f2'], certainty: 'supported' },
    ],
  },
  {
    id: 'delivery',
    icon: 'package',
    sender: 'Courier update',
    text: 'Courier update: your parcel is on hold due to an unpaid fee of 25. Pay within 12 hours at parcel-redelivery.example or it will be returned.',
    verdict: 'suspicious',
    score: 58,
    confidence: 'medium',
    scamType: 'fake_delivery',
    findings: [
      {
        id: 'f1',
        quote: 'an unpaid fee of 25',
        category: 'upfront_payment',
        severity: 'medium',
        confidence: 'medium',
      },
      {
        id: 'f2',
        quote: 'Pay within 12 hours',
        category: 'urgency_pressure',
        severity: 'medium',
        confidence: 'high',
      },
      {
        id: 'f3',
        quote: 'parcel-redelivery.example',
        category: 'lookalike_domain',
        severity: 'medium',
        confidence: 'low',
      },
      {
        id: 'f4',
        quote: 'Courier update',
        category: 'unverified_identity',
        severity: 'low',
        confidence: 'medium',
      },
    ],
    stages: [
      { stage: 'lure', findingIds: ['f1', 'f4'], certainty: 'supported' },
      { stage: 'pressure', findingIds: ['f2'], certainty: 'supported' },
      { stage: 'requested_action', findingIds: ['f3'], certainty: 'supported' },
    ],
  },
];

export function getSample(id: unknown): SampleCase | undefined {
  return sampleCases.find((s) => s.id === id);
}

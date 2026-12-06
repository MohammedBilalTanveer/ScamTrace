import { ScenarioSchema, type Scenario } from '../../types/scenarios';
import jobFee from './upfront-job-fee.json';
import suspension from './account-suspension-alert.json';
import delivery from './delivery-fee-trap.json';

/** Validated at load: malformed scenario data fails fast in tests and development. */
export const scenarios: Scenario[] = [jobFee, suspension, delivery].map((s) =>
  ScenarioSchema.parse(s),
);

export function getScenario(id: string | undefined): Scenario | undefined {
  return scenarios.find((s) => s.id === id);
}

import 'i18next';
import type { enResources } from './index';

/** Typed keys: a typo or a key missing from the English catalog fails the type check. */
declare module 'i18next' {
  interface CustomTypeOptions {
    defaultNS: 'common';
    resources: typeof enResources;
  }
}

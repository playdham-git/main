/**
 * Playdham — central branding & company configuration.
 * Every page, email, receipt and admin panel must import from here.
 * DO NOT hardcode company info elsewhere.
 */

export const BRAND = {
  name: 'Playdham',
  // Cache-bust — bump when the logo asset is replaced so browsers refetch.
  logoUrl: '/logo.png?v=6',
  logoAlt: 'Playdham',
  primary: '#6C2BFF',
  gold: '#FFD54A',
  // Aspect ratio of the shipped logo asset (width / height). Playdham emblem is ~0.793.
  logoAspect: 406 / 512,
};

export const COMPANY = {
  legalName: 'PRIZE LEAGUE LTD',
  companyNumber: '17338919',
  incorporatedOn: '14 July 2026',
  companyType: 'Private company limited by shares',
  jurisdiction: 'England and Wales',
  registeredOffice: {
    line1: '118 Windsor Road',
    line2: 'London',
    country: 'England',
    postcode: 'E7 0RB',
    countryFull: 'United Kingdom',
  },
  website: 'https://www.prizeleague.co.uk',
  emails: {
    general: 'info@prizeleague.co.uk',
    support: 'support@prizeleague.co.uk',
  },
};

// Address block formatted for postal + legal displays.
export const REGISTERED_ADDRESS_ONE_LINE =
  '118 Windsor Road, London, England, E7 0RB, United Kingdom';

// Legal footer statement — MUST appear in site footer.
export const LEGAL_FOOTER =
  'Playdham is operated by PRIZE LEAGUE LTD, a company registered in ' +
  'England and Wales under company number 17338919. Registered office: ' +
  '118 Windsor Road, London, England, E7 0RB, United Kingdom.';

// Default free postal entry address (super-admin editable via /admin/company-settings).
export const POSTAL_ENTRY = {
  header: 'Free Postal Entry',
  legalName: 'PRIZE LEAGUE LTD',
  line1: '118 Windsor Road',
  line2: 'London',
  country: 'England',
  postcode: 'E7 0RB',
  countryFull: 'United Kingdom',
};

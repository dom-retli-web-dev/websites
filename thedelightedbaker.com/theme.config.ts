import type { ThemeConfig } from './types/theme-config.d.ts';

import enStrings from './src/i18n/en.json' with { type: 'json' };

/**
 * The only pages search engines should list. Everything else (leftover template pages such as
 * /docs, /pricing or /blog, the private /bread-list, legal pages) gets `noindex` and stays out of
 * the sitemap. Add a path here when a new public page goes live.
 */
export const indexablePaths = ['/', '/about', '/menu', '/join'];

/** Local business details for Google's Bakery structured data (home page). No street address on purpose: home-based, pickup details are shared privately. */
export const business = {
  city: 'Livonia',
  region: 'MI',
  country: 'US',
  areaServed: ['Livonia', 'Plymouth', 'Northville', 'Farmington', 'Farmington Hills', 'Westland'],
  instagram: 'https://www.instagram.com/thedelightedwife',
  founder: 'Aubrey',
};

/**
 * True when a URL path is in `indexablePaths`. Tolerates a trailing slash and the `.html` /
 * `/index.html` forms Astro reports while prerendering at build time.
 */
export const isIndexablePath = (pathname: string): boolean => {
  const path =
    pathname
      .replace(/(^|\/)index\.html$/, '$1')
      .replace(/\.html$/, '')
      .replace(/(.)\/+$/, '$1') || '/';
  return indexablePaths.includes(path);
};

export const themeConfig: ThemeConfig = {
  site: import.meta.env?.SITE_OVERRIDE || 'https://thedelightedbaker.com',
  primaryColor: '#b4835a',
  themeColor: '#5c3a2a',
  generateWebmanifest: true,
  name: 'The Delighted Baker',
  shortName: 'Delighted Baker',
  darkMode: false,
  robots: import.meta.env?.ROBOTS || 'index, follow',
  xHandle: 'delightedbaker',

  author: {
    type: 'Person',
    name: 'The Delighted Baker',
    url: 'https://thedelightedbaker.com',
    image: '',
  },
  publisher: {
    type: 'Organization',
    name: 'The Delighted Baker',
    url: 'https://thedelightedbaker.com',
    image: '',
  },

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
    languages: {
      en: 'English',
    },
    languageModules: {
      en: enStrings,
    },
  },

  // md(x) code block rendering
  expressiveCodeThemes: {
    light: 'min-light',
    dark: 'min-dark',
  },

  // content/article settings
  articles: {
    imageFallback: true,
    gridView: true,
    textOverImage: false,
    categories: true, // if set false, make sure to also remove category directories under /pages
    tags: true, // if set false, make sure to also remove tag directories under /pages
    entriesPerPage: 4,
    tocMaxDepth: 3,
    defaults: {
      author: {
        name: 'Jane Doe',
        url: 'https://en.wikipedia.org/wiki/Jane_Doe_(disambiguation)',
      },
    },
    social: {
      // default values - can be overridden at the Single component level
      xHandle: 'example', // to be added as "via @handle" in the tweet
      buttons: {
        email: true,
        facebook: true,
        hackernews: true,
        linkedin: true,
        pinterest: false,
        reddit: true,
        telegram: false,
        x: true,
        whatsapp: false,
      },
      buttonsSmallScreen: {
        email: true,
        facebook: true,
        hackernews: false,
        linkedin: true,
        pinterest: false,
        reddit: true,
        telegram: true,
        x: true,
        whatsapp: true,
      },
    },
  },

  // promotion settings
  promotions: {
    newsletterSignup: false,
    footerBanner: false,
    navAd: false,
    topBanner: false,
    heroChip: false,
  },

  // for the purpose of this demo, we render intergration options on-demand instead of prerendering them.
  onDemandRenderedCollections: ['integration_options'],

  // you can also dynamically integrate events from your Add to Calendar PRO account (https://add-to-calendar-pro.com/), having your API key set as environment variable ADD_TO_CALENDAR_PRO_API_KEY.
  dynamicEvents: {
    pullFromAddToCalendarPro: false,
    filterBy: {
      from: '',
      to: '',
      group: '',
    },
  },

  // LLM and coding assistant settings
  llms: {
    autoGeneration: true,
    intro: 'The Delighted Baker is a sourdough bread micro bakery in Livonia, Michigan, run by baker Aubrey. It bakes small-batch sourdough loaves, bagels, and seasonal bakes for Livonia, Plymouth, Northville, Farmington, Farmington Hills, and Westland.',
    excludePagesPattern: [],
    includePages: [],
    addArticles: 'selected',
    addEvents: 'all',
    addFAQ: 'all',
  },

  askAiTrigger: 'Tell me about The Delighted Baker — the breads, the ingredients, and what is available this week.',
};

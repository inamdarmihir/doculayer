// @ts-check

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: 'DocuLayer',
  tagline: 'The live documentation layer for AI agents',
  favicon: 'img/favicon.ico',

  url: 'https://inamdarmihir.github.io',
  baseUrl: '/doculyayer/',

  organizationName: 'inamdarmihir',
  projectName: 'doculyayer',
  trailingSlash: false,
  deploymentBranch: 'gh-pages',

  onBrokenLinks: 'throw',
  markdown: {
    hooks: {
      onBrokenMarkdownLinks: 'warn',
    },
  },

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  presets: [
    [
      'classic',
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          sidebarPath: './sidebars.js',
          editUrl: 'https://github.com/inamdarmihir/doculyayer/edit/main/website/',
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      }),
    ],
  ],

  themeConfig:
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
    ({
      image: 'img/doculayer-social.png',
      colorMode: {
        defaultMode: 'dark',
        disableSwitch: false,
        respectPrefersColorScheme: true,
      },
      navbar: {
        title: 'DocuLayer',
        logo: {
          alt: 'DocuLayer Logo',
          src: 'img/logo.svg',
        },
        items: [
          {
            type: 'docSidebar',
            sidebarId: 'docsSidebar',
            position: 'left',
            label: 'Docs',
          },
          {
            href: 'https://pypi.org/project/doculayer/',
            label: 'PyPI',
            position: 'right',
          },
          {
            href: 'https://github.com/inamdarmihir/doculyayer',
            label: 'GitHub',
            position: 'right',
          },
        ],
      },
      footer: {
        style: 'dark',
        links: [
          {
            title: 'Docs',
            items: [
              { label: 'Getting Started', to: '/docs/intro' },
              { label: 'MCP Tools', to: '/docs/tools' },
              { label: 'Python Library', to: '/docs/library' },
              { label: 'CLI Reference', to: '/docs/cli' },
            ],
          },
          {
            title: 'Project',
            items: [
              { label: 'GitHub', href: 'https://github.com/inamdarmihir/doculyayer' },
              { label: 'PyPI', href: 'https://pypi.org/project/doculayer/' },
              { label: 'Issues', href: 'https://github.com/inamdarmihir/doculyayer/issues' },
            ],
          },
        ],
        copyright: `Copyright © ${new Date().getFullYear()} DocuLayer. Apache 2.0 License.`,
      },
      prism: {
        theme: require('prism-react-renderer').themes.github,
        darkTheme: require('prism-react-renderer').themes.dracula,
        additionalLanguages: ['bash', 'python', 'json'],
      },
    }),
};

module.exports = config;

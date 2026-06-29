/** @type {import('@docusaurus/plugin-content-docs').SidebarsConfig} */
const sidebars = {
  docsSidebar: [
    {
      type: 'doc',
      id: 'intro',
      label: 'Introduction',
    },
    {
      type: 'category',
      label: 'Getting Started',
      collapsed: false,
      items: ['install', 'ide-setup'],
    },
    {
      type: 'category',
      label: 'Reference',
      collapsed: false,
      items: ['tools', 'library', 'cli', 'config', 'identifiers'],
    },
    {
      type: 'category',
      label: 'Deep Dives',
      collapsed: true,
      items: ['how-it-works', 'llms-txt', 'vs-rag'],
    },
    {
      type: 'doc',
      id: 'contributing',
      label: 'Contributing',
    },
  ],
};

module.exports = sidebars;

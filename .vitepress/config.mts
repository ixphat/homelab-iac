import { readdirSync, readFileSync } from 'node:fs'
import { join, posix } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitepress'

const docs = fileURLToPath(new URL('../docs', import.meta.url))
const repo = 'https://github.com/ixphat/homelab-iac/blob/main/'

function page(file: string) {
  const title = readFileSync(join(docs, file), 'utf8').match(/^# (.+)$/m)?.[1] ?? file
  return { text: title, link: '/' + file.replace(/(README)?\.md$/, '') }
}

function folder(dir: string) {
  return readdirSync(join(docs, dir)).filter((f) => f.endsWith('.md')).sort().map((f) => page(`${dir}/${f}`))
}

export default defineConfig({
  title: 'homelab-iac',
  description: 'How this Proxmox homelab is built, run and audited',
  srcDir: 'docs',
  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/logo-light.svg', media: '(prefers-color-scheme: light)' }],
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/logo-dark.svg', media: '(prefers-color-scheme: dark)' }],
  ],
  rewrites: (id) => id.replace(/(^|\/)README\.md$/, '$1index.md'),
  // ADR-021: docs/README.md stays plain Markdown for GitHub; the site adds the home layout here
  transformPageData(pageData) {
    if (pageData.filePath !== 'README.md') return
    pageData.frontmatter.layout = 'home'
    pageData.frontmatter.hero = {
      name: 'homelab-iac',
      text: 'A Proxmox homelab as code',
      tagline: 'OpenTofu and Ansible, with audit evidence for every change',
      image: { light: '/logo-light.svg', dark: '/logo-dark.svg', alt: '' },
      actions: [
        { theme: 'brand', text: 'Get started', link: '/getting-started/overview' },
        { theme: 'alt', text: 'Concepts', link: '/concepts/architecture' },
      ],
    }
    pageData.frontmatter.features = [
      { title: 'Getting started', details: 'Overview, prerequisites, repo layout and IDs.', link: '/getting-started/overview' },
      { title: 'Concepts', details: 'Architecture, request flow, secrets, backups and monitoring.', link: '/concepts/architecture' },
      { title: 'Guides', details: 'Runbooks: run a playbook, add a service, restore a backup.', link: '/runbooks/run-a-playbook' },
      { title: 'Reference', details: 'Policies, inventories, registers, decisions and audits.', link: '/policies/backup-policy' },
    ]
  },
  markdown: {
    // ADR-021: docs hold Jinja {{ }} and <placeholders> as text; render them, never compile them
    html: false,
    config(md) {
      const render = md.renderer.render.bind(md.renderer)
      md.renderer.render = (...args) => `<div v-pre>${render(...args)}</div>`
      // ADR-021: a link to a file the site does not serve (code, folders, configs) opens it on GitHub
      md.core.ruler.push('repo-links', (state) => {
        for (const token of state.tokens.flatMap((t) => t.children ?? [])) {
          const href = token.type === 'link_open' && token.attrGet('href')
          if (!href || /^[a-z][a-z0-9+.-]*:|^[#/]/i.test(href)) continue
          const [path, frag] = href.split('#')
          const target = posix.normalize(posix.join(posix.dirname(state.env.relativePath), path))
          if (!target.startsWith('../') && target.endsWith('.md')) continue
          token.attrSet('href', repo + posix.join('docs', target) + (frag ? '#' + frag : ''))
        }
      })
    },
  },
  themeConfig: {
    logo: { light: '/logo-light.svg', dark: '/logo-dark.svg' },
    search: { provider: 'local' },
    sidebar: [
      {
        text: 'Getting started',
        items: [
          page('getting-started/overview.md'),
          page('getting-started/prerequisites.md'),
          page('getting-started/repo-layout.md'),
          page('getting-started/ids.md'),
          { text: 'Docs index', link: '/' },
        ],
      },
      { text: 'Concepts', items: folder('concepts') },
      { text: 'Guides', items: [...folder('runbooks'), page('incident-response.md')] },
      {
        text: 'Reference',
        items: [
          { text: 'Policies', collapsed: true, items: folder('policies') },
          { text: 'Inventories', collapsed: true, items: [...folder('inventories'), page('software-inventory.md')] },
          {
            text: 'Security',
            collapsed: true,
            items: [...folder('security'), page('zero-trust-gap-assessment.md'), page('log-management.md')],
          },
          {
            text: 'Compliance',
            collapsed: true,
            items: [page('evidence-index.md'), page('cis-ig1-assessment.md'), ...folder('compliance')],
          },
          page('evidence-log.md'),
          page('risk-register.md'),
          page('board.md'),
          page('roadmap.md'),
          { text: 'Decisions (ADR)', collapsed: true, items: folder('decisions') },
          { text: 'Incidents', collapsed: true, items: folder('incidents') },
          { text: 'Audits', collapsed: true, items: folder('audit') },
        ],
      },
    ],
  },
})

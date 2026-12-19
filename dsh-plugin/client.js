/**
 * auditpipe-dsh — DeepSeek Harness client plugin.
 *
 * Adds a right-sidebar page tab, "Audit passport · paper", that shows the
 * Audit Passport (REPORT.html) produced by auditpipe_report. Open it from the
 * right sidebar's guide page. The passport is rendered inside a sandboxed
 * iframe (scripts blocked), fed by the host plugin's same-origin route
 * /auditpipe/api/passport.
 */
window.__ModuleLoader__.load({
  id: 'auditpipe-dsh',
  factory(require) {
    const React = require('react')
    const h = React.createElement
    const { useCallback, useEffect, useState } = React

    const NS = 'auditpipePassport'
    const TAB_ID = 'auditpipe-dsh/passport'
    const TAB_KIND = 'auditpipe-passport'
    const API = '/auditpipe/api/passport'
    const LS_KEY = 'auditpipe-dsh.passport.config'

    const zh = {
      'type.label': '审计凭证 · 论文',
      'guide.title': '审计凭证（论文）',
      'guide.description': '在侧边栏查看 auditpipe 生成的 Audit Passport',
      'toolbar.config': 'audit.toml 路径',
      'toolbar.show': '显示',
      'toolbar.refresh': '刷新',
      loading: '正在读取审计凭证…',
      failed: '读取失败：',
    }
    const en = {
      'type.label': 'Audit passport · paper',
      'guide.title': 'Audit passport (paper)',
      'guide.description': 'View the auditpipe Audit Passport in the sidebar',
      'toolbar.config': 'audit.toml path',
      'toolbar.show': 'Show',
      'toolbar.refresh': 'Refresh',
      loading: 'Loading the audit passport…',
      failed: 'Failed to load: ',
    }

    const styles = {
      root: { display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 },
      bar: {
        display: 'flex', gap: 8, alignItems: 'center', padding: '8px 10px',
        borderBottom: '1px solid var(--dsw-alias-border-l1)', flex: '0 0 auto',
      },
      input: {
        flex: 1, minWidth: 0, fontSize: 12, padding: '4px 8px', borderRadius: 6,
        border: '1px solid var(--dsw-alias-border-l1)', background: 'var(--dsw-alias-bg-layer-1)',
        color: 'var(--dsw-alias-label-primary)', outline: 'none',
      },
      button: {
        fontSize: 12, padding: '4px 10px', borderRadius: 6, whiteSpace: 'nowrap',
        border: '1px solid var(--dsw-alias-border-l2)', background: 'transparent',
        color: 'var(--dsw-alias-label-primary)', cursor: 'pointer',
      },
      stage: { flex: '1 1 auto', minHeight: 0, position: 'relative' },
      frame: { width: '100%', height: '100%', border: 0, display: 'block', background: 'var(--dsw-alias-bg-base)' },
      notice: { padding: 16, color: 'var(--dsw-alias-label-secondary)', fontSize: 13, lineHeight: 1.6 },
    }

    function PassportBody(props) {
      const t = typeof props.t === 'function' ? props.t : (key) => (zh[key] ?? key)
      let scheme = 'light'
      try {
        if (typeof props.useTheme === 'function') {
          scheme = props.useTheme((snap) => (snap && snap.active && snap.active.colorScheme) || 'light') || 'light'
        }
      } catch {
        scheme = 'light'
      }

      const [config, setConfig] = useState(() => {
        try {
          return localStorage.getItem(LS_KEY) || ''
        } catch {
          return ''
        }
      })
      const [view, setView] = useState({ status: 'loading', html: '', error: '' })

      const load = useCallback((nextConfig) => {
        setView({ status: 'loading', html: '', error: '' })
        const query = '?theme=' + encodeURIComponent(scheme) + (nextConfig ? '&config=' + encodeURIComponent(nextConfig) : '')
        fetch(API + query, { headers: { accept: 'text/html, application/json' } })
          .then(async (response) => {
            const type = response.headers.get('content-type') || ''
            if (response.ok && type.indexOf('text/html') >= 0) {
              const html = await response.text()
              setView({ status: 'ready', html, error: '' })
              return
            }
            let message = ''
            try {
              const data = await response.json()
              message = String((data && (data.hint || data.error)) || '')
            } catch {
              message = ''
            }
            setView({ status: 'error', html: '', error: message || ('HTTP ' + response.status) })
          })
          .catch((err) => setView({ status: 'error', html: '', error: String((err && err.message) || err) }))
      }, [scheme])

      useEffect(() => {
        load(config)
        // eslint-disable-next-line react-hooks/exhaustive-deps
      }, [scheme])

      const show = useCallback(() => {
        try {
          localStorage.setItem(LS_KEY, config)
        } catch {
          // Storage is optional; loading still works.
        }
        load(config)
      }, [config, load])

      const stage = view.status === 'ready'
        ? h('iframe', {
          title: t('type.label'),
          srcDoc: view.html,
          sandbox: 'allow-popups allow-popups-to-escape-sandbox',
          style: styles.frame,
        })
        : h('div', { style: styles.notice }, view.status === 'loading' ? t('loading') : t('failed') + (view.error || ''))

      return h('div', { 'data-auditpipe-passport': true, style: styles.root },
        h('div', { style: styles.bar },
          h('input', {
            type: 'text',
            value: config,
            spellCheck: false,
            placeholder: t('toolbar.config'),
            'aria-label': t('toolbar.config'),
            onChange: (event) => setConfig(event.target.value),
            onKeyDown: (event) => {
              if (event.key === 'Enter') show()
            },
            style: styles.input,
          }),
          h('button', { type: 'button', onClick: show, style: styles.button }, t('toolbar.show')),
          h('button', { type: 'button', onClick: () => load(config), style: styles.button }, t('toolbar.refresh')),
        ),
        h('div', { style: styles.stage }, stage),
      )
    }

    return {
      inject: ['slots', 'sidebarRightTabs', 'locale'],
      apply(ctx) {
        const t = ctx.locale.bind(NS)
        ctx.effect(() => ctx.locale.register(NS, { zh, en, ja: en, es: en, fr: en, de: en, ru: en, pt: en }), 'auditpipe-dsh: passport dictionaries')
        ctx.effect(() => ctx.sidebarRightTabs.register({
          id: TAB_ID,
          kind: TAB_KIND,
          priority: 'extension',
          title: () => t('type.label'),
          guide: [{
            id: 'passport',
            order: 31,
            title: () => t('guide.title'),
            description: () => t('guide.description'),
          }],
        }), 'auditpipe-dsh: passport tab type')
        ctx.effect(() => ctx.slots.inject('sidebar.right.pane.tab', () => ctx.slots.register(
          { name: 'sidebar.right.pane.tab', key: TAB_ID, locale: NS },
          PassportBody,
        )), 'auditpipe-dsh: passport tab body')
      },
    }
  },
})

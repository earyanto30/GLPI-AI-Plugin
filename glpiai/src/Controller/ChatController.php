<?php

declare(strict_types=1);

namespace GlpiPlugin\Glpiai\Controller;

use Glpi\Controller\AbstractController;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\Routing\Attribute\Route;

final class ChatController extends AbstractController
{
    #[Route('/chat', name: 'chat', methods: ['GET'])]
    #[Route('/', name: 'index', methods: ['GET'])]
    public function __invoke(): Response
    {
        \Session::checkLoginUser();

        global $CFG_GLPI;

        $userName     = (string) ($_SESSION['glpiname'] ?? '');
        $profileName  = (string) ($_SESSION['glpiactiveprofile']['name'] ?? '');
        $canConfig    = \Session::haveRight('config', \UPDATE);
        $pluginWebDir = method_exists(\Plugin::class, 'getWebDir')
            ? \Plugin::getWebDir('glpiai')
            : (($CFG_GLPI['root_doc'] ?? '') . '/plugins/glpiai');
        $configUrl    = $pluginWebDir . '/front/config.form.php';
        $convApiUrl   = $pluginWebDir . '/ajax/conversations.php';
        $streamApiUrl = $pluginWebDir . '/ajax/chat_stream.php';
        $uploadApiUrl = $pluginWebDir . '/ajax/upload.php';

        ob_start();

        \Html::header(
            __('AI Assistant', 'glpiai'),
            $_SERVER['REQUEST_URI'] ?? '',
            'glpiai',
            'chat'
        );
        ?>
<div class="glpiai-fullpage">
  <div class="card border-0 rounded-0 h-100 overflow-hidden">
    <div class="d-flex h-100">
      <!-- Left Sidebar: Chat History -->
      <aside id="glpiai-sidebar" class="border-end d-flex flex-column" style="width: 268px; min-width: 268px; background: #f8fafc;">
        <div class="p-3 d-flex flex-column gap-2">
          <button type="button" id="glpiai-new-chat-btn" class="btn btn-primary w-100">
            <i class="ti ti-plus me-1"></i><?php echo htmlspecialchars(__('New Chat', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>
          </button>
          <input
            type="search"
            id="glpiai-conv-search"
            class="form-control form-control-sm"
            placeholder="<?php echo htmlspecialchars(__('Search chats...', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>"
          >
        </div>
        <div id="glpiai-conv-list" class="flex-grow-1 overflow-auto p-2">
          <div class="text-muted small text-center py-3"><?php echo htmlspecialchars(__('Loading chats...', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?></div>
        </div>
        <div class="p-2 border-top small text-muted d-flex align-items-center justify-content-between">
          <span class="text-truncate">
            <i class="ti ti-user me-1"></i><?php echo htmlspecialchars($userName, ENT_QUOTES, 'UTF-8'); ?>
          </span>
          <?php if ($profileName !== '') : ?>
            <span class="badge bg-secondary-lt"><?php echo htmlspecialchars($profileName, ENT_QUOTES, 'UTF-8'); ?></span>
          <?php endif; ?>
        </div>
      </aside>

      <!-- Right Main Pane -->
      <div class="d-flex flex-column flex-grow-1 bg-white" style="min-width: 0;">
        <div class="d-flex align-items-center justify-content-between px-3 py-2 border-bottom">
          <div class="d-flex align-items-center gap-2 text-truncate">
            <button type="button" id="glpiai-sidebar-toggle" class="btn btn-outline-secondary btn-sm d-md-none" title="Toggle History">
              <i class="ti ti-layout-sidebar"></i>
            </button>
            <span class="avatar avatar-sm bg-primary-lt text-primary flex-shrink-0">
              <i class="ti ti-robot"></i>
            </span>
            <h3 id="glpiai-chat-title" class="card-title mb-0 text-truncate"><?php echo htmlspecialchars(__('New Chat', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?></h3>
          </div>
          <div class="d-flex align-items-center gap-2 flex-shrink-0">
            <?php if ($canConfig) : ?>
              <a href="<?php echo htmlspecialchars($configUrl, ENT_QUOTES, 'UTF-8'); ?>" class="btn btn-outline-secondary btn-sm">
                <i class="ti ti-settings me-1"></i><?php echo htmlspecialchars(__('Settings', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>
              </a>
            <?php endif; ?>
          </div>
        </div>

        <div id="glpiai-messages" class="flex-grow-1 overflow-auto px-3 py-4">
          <div id="glpiai-messages-inner" class="glpiai-center-col">
            <div id="glpiai-empty-state" class="text-center text-muted my-5 py-4">
              <div class="avatar avatar-lg bg-primary-lt text-primary mb-3">
                <i class="ti ti-robot" style="font-size: 1.75rem;"></i>
              </div>
              <h2 class="mb-1 text-dark"><?php echo htmlspecialchars(sprintf(__('Hello, %s', 'glpiai'), $userName ?: 'there'), ENT_QUOTES, 'UTF-8'); ?></h2>
              <p class="mb-4 text-muted"><?php echo htmlspecialchars(__('Ask about GLPI tickets, assets, users, or attach an image.', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?></p>
              <div class="d-flex flex-wrap justify-content-center gap-2">
                <button type="button" class="btn btn-outline-primary btn-sm glpiai-starter" data-prompt="Give me a summary of GLPI assets and open tickets">
                  <?php echo htmlspecialchars(__('Asset & Ticket Summary', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>
                </button>
                <button type="button" class="btn btn-outline-primary btn-sm glpiai-starter" data-prompt="Show me the top 5 computer manufacturers by count">
                  <?php echo htmlspecialchars(__('Top Computer Manufacturers', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>
                </button>
                <button type="button" class="btn btn-outline-primary btn-sm glpiai-starter" data-prompt="List the first 10 active GLPI users">
                  <?php echo htmlspecialchars(__('List Active Users', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>
                </button>
              </div>
            </div>
          </div>
        </div>

        <div id="glpiai-typing" class="glpiai-center-col px-3 py-1 d-none align-items-center gap-2 text-muted small">
          <span class="spinner-border spinner-border-sm text-primary" role="status" aria-hidden="true"></span>
          <span><?php echo htmlspecialchars(__('AI Assistant is thinking...', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?></span>
        </div>

        <div class="glpiai-composer-wrap">
          <div class="glpiai-composer-box">
            <div id="glpiai-pending-attachments" class="d-none flex-wrap gap-2 mb-2 px-1"></div>
            <form id="glpiai-chat-form" class="d-flex gap-2 align-items-center">
              <input type="file" id="glpiai-file-input" accept="image/png,image/jpeg,image/gif,image/webp,application/pdf,.pdf" multiple class="d-none">
              <button type="button" id="glpiai-attach-btn" class="btn btn-outline-secondary btn-icon flex-shrink-0" style="width: 36px; height: 36px;" title="<?php echo htmlspecialchars(__('Attach image or PDF (PNG, JPG, GIF, WEBP, PDF)', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>">
                <i class="ti ti-paperclip"></i>
              </button>
              <textarea
                id="glpiai-input"
                class="form-control border-0 shadow-none bg-transparent px-1"
                rows="1"
                placeholder="<?php echo htmlspecialchars(__('Ask GLPI AI or paste an image...', 'glpiai'), ENT_QUOTES, 'UTF-8'); ?>"
                style="resize: none; height: 36px; line-height: 1.4;"
              ></textarea>
              <button type="submit" id="glpiai-send-btn" class="btn btn-primary px-3 flex-shrink-0" style="height: 36px;">
                <i class="ti ti-send"></i>
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<style>
  .page-body:has(.glpiai-fullpage) {
    padding: 0 !important;
    margin: 0 !important;
  }
  .page-body:has(.glpiai-fullpage) > .container-fluid,
  .page-body:has(.glpiai-fullpage) > .container-xl {
    padding: 0 !important;
    margin: 0 !important;
    max-width: 100% !important;
  }
  .glpiai-fullpage {
    width: 100%;
    height: calc(100vh - 62px);
    min-height: 520px;
  }
  .glpiai-center-col {
    max-width: 820px;
    width: 100%;
    margin: 0 auto;
  }
  .glpiai-composer-wrap {
    max-width: 820px;
    width: 100%;
    margin: 0 auto;
    padding: 0.5rem 1rem 1.15rem;
  }
  .glpiai-composer-box {
    background: #ffffff;
    border: 1px solid var(--tblr-border-color, #dce1e7);
    border-radius: var(--tblr-border-radius, 4px);
    padding: 0.45rem 0.65rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
  }
  .glpiai-composer-box:focus-within {
    border-color: var(--tblr-primary, #206bc4);
    box-shadow: 0 4px 20px rgba(32, 107, 196, 0.12);
  }
  @media (max-width: 767.98px) {
    #glpiai-sidebar {
      position: absolute;
      z-index: 20;
      height: 100%;
      left: 0;
      top: 0;
      display: none !important;
    }
    #glpiai-sidebar.glpiai-sidebar-open {
      display: flex !important;
    }
  }
  .glpiai-conv-item {
    border-radius: 6px;
    padding: 0.45rem 0.6rem;
    cursor: pointer;
    transition: background-color 0.15s ease;
  }
  .glpiai-conv-item:hover {
    background-color: rgba(var(--tblr-primary-rgb, 32, 107, 196), 0.08);
  }
  .glpiai-conv-item.active {
    background-color: rgba(var(--tblr-primary-rgb, 32, 107, 196), 0.14);
    font-weight: 600;
  }
  .glpiai-conv-actions {
    opacity: 0;
    transition: opacity 0.15s ease;
  }
  .glpiai-conv-item:hover .glpiai-conv-actions,
  .glpiai-conv-item.active .glpiai-conv-actions {
    opacity: 1;
  }
  .glpiai-bubble {
    max-width: 82%;
    word-wrap: break-word;
  }
  .glpiai-bubble-user {
    border-radius: var(--tblr-border-radius, 4px);
  }
  .glpiai-bubble-assistant {
    max-width: 100%;
    width: 100%;
    background: transparent;
  }
  .glpiai-bubble pre {
    background: #1e293b;
    color: #f8fafc;
    padding: 0.75rem;
    padding-top: 2rem;
    border-radius: 6px;
    overflow-x: auto;
    margin: 0.5rem 0;
    font-size: 0.85rem;
    position: relative;
  }
  .glpiai-copy-btn {
    position: absolute;
    top: 0.35rem;
    right: 0.35rem;
    font-size: 0.75rem;
    padding: 0.15rem 0.45rem;
  }
  .glpiai-tools-details summary {
    cursor: pointer;
    user-select: none;
  }
  .glpiai-bubble code {
    background: rgba(100, 116, 139, 0.15);
    padding: 0.1rem 0.35rem;
    border-radius: 4px;
    font-size: 0.85em;
  }
  .glpiai-bubble pre code {
    background: transparent;
    padding: 0;
  }
  .glpiai-bubble ul,
  .glpiai-bubble ol {
    margin: 0.4rem 0;
    padding-left: 1.25rem;
  }
  .glpiai-bubble table {
    font-size: 0.875rem;
  }
  .glpiai-bubble h4,
  .glpiai-bubble h5,
  .glpiai-bubble h6 {
    margin-top: 0.6rem;
    margin-bottom: 0.35rem;
    font-weight: 600;
  }
</style>

<script>
(function () {
  'use strict';

  const CONV_API_URL = <?php echo json_encode($convApiUrl, JSON_UNESCAPED_SLASHES); ?>;
  const STREAM_API_URL = <?php echo json_encode($streamApiUrl, JSON_UNESCAPED_SLASHES); ?>;
  const UPLOAD_API_URL = <?php echo json_encode($uploadApiUrl, JSON_UNESCAPED_SLASHES); ?>;

  const sidebarEl = document.getElementById('glpiai-sidebar');
  const sidebarToggleBtn = document.getElementById('glpiai-sidebar-toggle');
  const newChatBtn = document.getElementById('glpiai-new-chat-btn');
  const convSearchEl = document.getElementById('glpiai-conv-search');
  const convListEl = document.getElementById('glpiai-conv-list');
  const chatTitleEl = document.getElementById('glpiai-chat-title');
  const messagesEl = document.getElementById('glpiai-messages');
  const messagesInnerEl = document.getElementById('glpiai-messages-inner');
  const emptyStateEl = document.getElementById('glpiai-empty-state');
  const typingEl = document.getElementById('glpiai-typing');
  const formEl = document.getElementById('glpiai-chat-form');
  const inputEl = document.getElementById('glpiai-input');
  const sendBtn = document.getElementById('glpiai-send-btn');
  const attachBtn = document.getElementById('glpiai-attach-btn');
  const fileInputEl = document.getElementById('glpiai-file-input');
  const pendingAttEl = document.getElementById('glpiai-pending-attachments');

  let activeConversationId = null;
  let conversations = [];
  let pendingAttachments = [];
  let isLoading = false;
  let searchQuery = '';
  let searchTimer = null;

  function getCsrfHeaders(withJson) {
    const headers = { 'Accept': 'application/json' };
    if (withJson) {
      headers['Content-Type'] = 'application/json';
    }
    const meta = document.querySelector('meta[property="glpi:csrf_token"], meta[name="glpi:csrf_token"]');
    const token = meta ? (meta.getAttribute('content') || '') : '';
    if (token) {
      headers['X-Glpi-Csrf-Token'] = token;
    }
    return headers;
  }

  function escapeHtml(text) {
    return String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function formatInline(line) {
    let s = line.replace(/`([^`\n]+)`/g, '<code>$1</code>');
    s = s.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
    s = s.replace(/__([^_\n]+)__/g, '<strong>$1</strong>');
    s = s.replace(/\*([^*\n]+)\*/g, '<em>$1</em>');
    return s;
  }

  function splitTableRow(row) {
    let trimmed = row.trim();
    if (trimmed.startsWith('|')) trimmed = trimmed.slice(1);
    if (trimmed.endsWith('|')) trimmed = trimmed.slice(0, -1);
    return trimmed.split('|').map(function (c) { return c.trim(); });
  }

  function renderMarkdown(rawText) {
    const codeBlocks = [];
    let text = String(rawText).replace(/\r\n/g, '\n');
    text = text.replace(/```([a-zA-Z0-9_-]*)\n?([\s\S]*?)```/g, function (_, _lang, code) {
      const idx = codeBlocks.length;
      codeBlocks.push('<pre><code>' + escapeHtml(code.replace(/\n$/, '')) + '</code></pre>');
      return '\n%%GLPIAI_CODEBLOCK_' + idx + '%%\n';
    });

    text = escapeHtml(text);

    const lines = text.split('\n');
    const out = [];
    const sepRegex = /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/;

    let i = 0;
    while (i < lines.length) {
      const line = lines[i];

      if (line.indexOf('|') !== -1 && i + 1 < lines.length && sepRegex.test(lines[i + 1])) {
        const headers = splitTableRow(line);
        const aligns = splitTableRow(lines[i + 1]).map(function (cell) {
          if (cell.startsWith(':') && cell.endsWith(':')) return 'center';
          if (cell.endsWith(':')) return 'right';
          return 'left';
        });

        let tableHtml = '<div class="table-responsive my-2"><table class="table table-sm table-bordered table-striped mb-0"><thead><tr>';
        headers.forEach(function (h, idx) {
          const align = aligns[idx] || 'left';
          tableHtml += '<th style="text-align:' + align + '">' + formatInline(h) + '</th>';
        });
        tableHtml += '</tr></thead><tbody>';

        i += 2;
        while (i < lines.length && lines[i].indexOf('|') !== -1 && lines[i].trim() !== '') {
          const cells = splitTableRow(lines[i]);
          tableHtml += '<tr>';
          for (let c = 0; c < headers.length; c++) {
            const align = aligns[c] || 'left';
            tableHtml += '<td style="text-align:' + align + '">' + formatInline(cells[c] || '') + '</td>';
          }
          tableHtml += '</tr>';
          i++;
        }
        tableHtml += '</tbody></table></div>';
        out.push(tableHtml);
        continue;
      }

      const hMatch = line.match(/^\s*(#{1,6})\s+(.+)$/);
      if (hMatch) {
        const level = Math.min(6, Math.max(4, hMatch[1].length + 2));
        out.push('<h' + level + '>' + formatInline(hMatch[2]) + '</h' + level + '>');
        i++;
        continue;
      }

      if (/^\s*(---+|\*\*\*+)\s*$/.test(line)) {
        out.push('<hr class="my-2">');
        i++;
        continue;
      }

      const bqMatch = line.match(/^\s*&gt;\s?(.*)$/);
      if (bqMatch) {
        out.push('<blockquote class="border-start border-3 ps-2 text-muted my-1">' + formatInline(bqMatch[1]) + '</blockquote>');
        i++;
        continue;
      }

      if (/^\s*[-*]\s+(.+)$/.test(line)) {
        let listHtml = '<ul>';
        while (i < lines.length) {
          const m = lines[i].match(/^\s*[-*]\s+(.+)$/);
          if (!m) break;
          listHtml += '<li>' + formatInline(m[1]) + '</li>';
          i++;
        }
        listHtml += '</ul>';
        out.push(listHtml);
        continue;
      }

      if (/^\s*\d+\.\s+(.+)$/.test(line)) {
        let listHtml = '<ol>';
        while (i < lines.length) {
          const m = lines[i].match(/^\s*\d+\.\s+(.+)$/);
          if (!m) break;
          listHtml += '<li>' + formatInline(m[1]) + '</li>';
          i++;
        }
        listHtml += '</ol>';
        out.push(listHtml);
        continue;
      }

      if (/^\s*%%GLPIAI_CODEBLOCK_\d+%%\s*$/.test(line)) {
        out.push(line.trim());
        i++;
        continue;
      }

      if (line.trim() === '') {
        out.push('');
      } else {
        out.push(formatInline(line) + '<br>');
      }
      i++;
    }

    let html = out.join('\n').replace(/(<br>\n?)+$/g, '');
    codeBlocks.forEach(function (block, idx) {
      html = html.replace('%%GLPIAI_CODEBLOCK_' + idx + '%%', block);
    });

    return html;
  }

  function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function clearMessagesDOM() {
    messagesEl.querySelectorAll('.glpiai-msg-row').forEach(function (el) {
      el.remove();
    });
    if (emptyStateEl) {
      emptyStateEl.classList.remove('d-none');
    }
  }

  function csvEscape(val) {
    const s = String(val || '').replace(/\r?\n/g, ' ').trim();
    if (/[",]/.test(s)) {
      return '"' + s.replace(/"/g, '""') + '"';
    }
    return s;
  }

  function enhanceRichBlocks(container) {
    container.querySelectorAll('pre').forEach(function (pre) {
      if (pre.querySelector('.glpiai-copy-btn')) return;
      const codeEl = pre.querySelector('code');
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn-sm btn-secondary glpiai-copy-btn';
      btn.textContent = 'Copy';
      btn.addEventListener('click', function () {
        const text = codeEl ? codeEl.textContent : pre.textContent;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () {
            btn.textContent = 'Copied';
            setTimeout(function () { btn.textContent = 'Copy'; }, 1500);
          });
        }
      });
      pre.appendChild(btn);
    });

    container.querySelectorAll('.table-responsive').forEach(function (wrap) {
      if (wrap.previousElementSibling && wrap.previousElementSibling.classList.contains('glpiai-table-bar')) return;
      const table = wrap.querySelector('table');
      if (!table) return;
      const bar = document.createElement('div');
      bar.className = 'glpiai-table-bar d-flex justify-content-end mb-1';
      const csvBtn = document.createElement('button');
      csvBtn.type = 'button';
      csvBtn.className = 'btn btn-outline-secondary btn-sm py-0 px-2';
      csvBtn.innerHTML = '<i class="ti ti-download me-1"></i>Export CSV';
      csvBtn.addEventListener('click', function () {
        const rows = [];
        table.querySelectorAll('tr').forEach(function (tr) {
          const cells = [];
          tr.querySelectorAll('th, td').forEach(function (cell) {
            cells.push(csvEscape(cell.textContent));
          });
          rows.push(cells.join(','));
        });
        const blob = new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'glpi-ai-table.csv';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      });
      bar.appendChild(csvBtn);
      wrap.parentNode.insertBefore(bar, wrap);
    });
  }

  function renderToolCallsDrawer(toolCalls) {
    if (!Array.isArray(toolCalls) || toolCalls.length === 0) return null;
    const details = document.createElement('details');
    details.className = 'glpiai-tools-details mt-2 pt-2 border-top small text-muted';
    const summary = document.createElement('summary');
    summary.textContent = 'Tools used (' + toolCalls.length + ')';
    details.appendChild(summary);

    const list = document.createElement('div');
    list.className = 'mt-1 d-flex flex-column gap-1';
    toolCalls.forEach(function (tc) {
      const item = document.createElement('div');
      item.className = 'bg-light rounded p-1 px-2';
      const nameEl = document.createElement('strong');
      nameEl.textContent = tc.name || 'tool';
      item.appendChild(nameEl);
      if (tc.arguments && Object.keys(tc.arguments).length > 0) {
        const argsEl = document.createElement('code');
        argsEl.className = 'ms-2';
        argsEl.textContent = JSON.stringify(tc.arguments);
        item.appendChild(argsEl);
      }
      list.appendChild(item);
    });
    details.appendChild(list);
    return details;
  }

  function isPdfAttachment(att) {
    return (att && att.mime === 'application/pdf') || /\.pdf$/i.test((att && att.filename) || '');
  }

  function renderPendingAttachments() {
    pendingAttEl.innerHTML = '';
    if (!pendingAttachments.length) {
      pendingAttEl.classList.add('d-none');
      pendingAttEl.classList.remove('d-flex');
      return;
    }
    pendingAttEl.classList.remove('d-none');
    pendingAttEl.classList.add('d-flex');
    pendingAttachments.forEach(function (att, idx) {
      const chip = document.createElement('div');
      chip.className = 'd-flex align-items-center gap-2 border rounded p-1 bg-white shadow-sm';
      if (isPdfAttachment(att)) {
        const icon = document.createElement('span');
        icon.className = 'avatar avatar-sm bg-red-lt text-red flex-shrink-0';
        icon.innerHTML = '<i class="ti ti-file-type-pdf"></i>';
        chip.appendChild(icon);
      } else {
        const img = document.createElement('img');
        img.src = att.preview_url;
        img.alt = att.filename;
        img.style.cssText = 'width: 38px; height: 38px; object-fit: cover; border-radius: 4px;';
        chip.appendChild(img);
      }
      const info = document.createElement('div');
      info.className = 'small';
      info.innerHTML = '<div class="text-truncate" style="max-width: 140px;">' + escapeHtml(att.filename) + '</div>' +
        '<span class="badge bg-azure-lt">Doc #' + att.document_id + '</span>';
      const rmBtn = document.createElement('button');
      rmBtn.type = 'button';
      rmBtn.className = 'btn btn-ghost-danger btn-icon btn-sm p-1';
      rmBtn.innerHTML = '<i class="ti ti-x"></i>';
      rmBtn.addEventListener('click', function () {
        pendingAttachments.splice(idx, 1);
        renderPendingAttachments();
      });
      chip.appendChild(info);
      chip.appendChild(rmBtn);
      pendingAttEl.appendChild(chip);
    });
  }

  async function uploadImageFile(file) {
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    const headers = getCsrfHeaders(false);
    attachBtn.disabled = true;
    try {
      const resp = await fetch(UPLOAD_API_URL, {
        method: 'POST',
        credentials: 'same-origin',
        headers: headers,
        body: fd,
      });
      const data = await resp.json();
      if (!resp.ok || data.error) {
        window.alert(data.error || 'Image upload failed.');
        return;
      }
      pendingAttachments.push(data);
      renderPendingAttachments();
    } catch (err) {
      window.alert('Upload error: ' + (err && err.message ? err.message : String(err)));
    } finally {
      attachBtn.disabled = false;
    }
  }

  function appendMessage(role, content, isError, toolCalls, attachments) {
    if (emptyStateEl) {
      emptyStateEl.classList.add('d-none');
    }

    const row = document.createElement('div');
    row.className = 'glpiai-msg-row d-flex mb-4 ' + (role === 'user' ? 'justify-content-end' : 'justify-content-start gap-3 align-items-start');

    if (role !== 'user') {
      const avatar = document.createElement('span');
      avatar.className = 'avatar avatar-sm bg-primary-lt text-primary flex-shrink-0 mt-1';
      avatar.innerHTML = '<i class="ti ti-robot"></i>';
      row.appendChild(avatar);
    }

    const bubble = document.createElement('div');
    if (role === 'user') {
      bubble.className = 'glpiai-bubble glpiai-bubble-user card bg-primary text-white border-0 shadow-sm';
    } else if (isError) {
      bubble.className = 'glpiai-bubble glpiai-bubble-assistant card bg-danger-lt border-danger';
    } else {
      bubble.className = 'glpiai-bubble glpiai-bubble-assistant';
    }

    const body = document.createElement('div');
    body.className = role === 'user' ? 'card-body py-2 px-3' : 'py-1 flex-grow-1';

    if (role === 'user') {
      body.innerHTML = escapeHtml(content).replace(/\n/g, '<br>');
      if (Array.isArray(attachments) && attachments.length > 0) {
        const attWrap = document.createElement('div');
        attWrap.className = 'd-flex flex-wrap gap-2 mt-2';
        attachments.forEach(function (att) {
          const link = document.createElement('a');
          link.href = att.preview_url || '#';
          link.target = '_blank';
          link.rel = 'noopener';
          link.title = (att.filename || 'file') + ' (Doc #' + att.document_id + ')';
          if (isPdfAttachment(att)) {
            link.className = 'd-inline-flex align-items-center gap-1 px-2 py-1 rounded bg-white text-dark text-decoration-none small';
            link.innerHTML = '<i class="ti ti-file-type-pdf text-red"></i><span class="text-truncate" style="max-width: 160px;">' +
              escapeHtml(att.filename || ('document_' + att.document_id + '.pdf')) + '</span>';
          } else {
            const img = document.createElement('img');
            img.src = att.preview_url || '';
            img.alt = att.filename || 'image';
            img.style.cssText = 'max-width: 160px; max-height: 120px; border-radius: 6px; object-fit: cover; border: 1px solid rgba(255,255,255,0.35);';
            link.appendChild(img);
          }
          attWrap.appendChild(link);
        });
        body.appendChild(attWrap);
      }
    } else {
      body.innerHTML = renderMarkdown(content);
      enhanceRichBlocks(body);
      const drawer = renderToolCallsDrawer(toolCalls);
      if (drawer) {
        body.appendChild(drawer);
      }
    }

    bubble.appendChild(body);
    row.appendChild(bubble);
    messagesInnerEl.appendChild(row);
    scrollToBottom();
    return body;
  }

  function setLoading(loading) {
    isLoading = loading;
    inputEl.disabled = loading;
    sendBtn.disabled = loading;
    if (loading) {
      typingEl.classList.remove('d-none');
      typingEl.classList.add('d-flex');
    } else {
      typingEl.classList.add('d-none');
      typingEl.classList.remove('d-flex');
    }
  }

  function renderSidebar() {
    convListEl.innerHTML = '';
    if (!conversations.length) {
      convListEl.innerHTML = '<div class="text-muted small text-center py-3">No saved chats yet.</div>';
      return;
    }

    conversations.forEach(function (conv) {
      const item = document.createElement('div');
      item.className = 'glpiai-conv-item d-flex align-items-center justify-content-between mb-1' +
        (conv.id === activeConversationId ? ' active' : '');

      const titleSpan = document.createElement('span');
      titleSpan.className = 'text-truncate small flex-grow-1 me-1';
      titleSpan.textContent = conv.title || 'New Chat';
      titleSpan.title = conv.title || 'New Chat';

      const actions = document.createElement('div');
      actions.className = 'glpiai-conv-actions d-flex align-items-center gap-1 flex-shrink-0';

      const renameBtn = document.createElement('button');
      renameBtn.type = 'button';
      renameBtn.className = 'btn btn-ghost-secondary btn-icon btn-sm p-1';
      renameBtn.title = 'Rename';
      renameBtn.innerHTML = '<i class="ti ti-pencil"></i>';
      renameBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        const nextTitle = window.prompt('Rename chat:', conv.title || 'New Chat');
        if (nextTitle && nextTitle.trim()) {
          renameConversation(conv.id, nextTitle.trim());
        }
      });

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'btn btn-ghost-danger btn-icon btn-sm p-1';
      delBtn.title = 'Delete';
      delBtn.innerHTML = '<i class="ti ti-trash"></i>';
      delBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        deleteConversation(conv.id);
      });

      actions.appendChild(renameBtn);
      actions.appendChild(delBtn);
      item.appendChild(titleSpan);
      item.appendChild(actions);

      item.addEventListener('click', function () {
        loadConversation(conv.id);
        sidebarEl.classList.remove('glpiai-sidebar-open');
      });

      convListEl.appendChild(item);
    });
  }

  async function fetchConversations(autoSelectLatest) {
    try {
      let url = CONV_API_URL;
      if (searchQuery) {
        url += '?q=' + encodeURIComponent(searchQuery);
      }
      const resp = await fetch(url, {
        method: 'GET',
        credentials: 'same-origin',
        headers: getCsrfHeaders(false),
      });
      const data = await resp.json();
      conversations = Array.isArray(data.conversations) ? data.conversations : [];
      renderSidebar();
      if (autoSelectLatest && !activeConversationId && conversations.length > 0) {
        await loadConversation(conversations[0].id);
      }
    } catch (_err) {
      convListEl.innerHTML = '<div class="text-danger small text-center py-3">Failed to load history.</div>';
    }
  }

  async function loadConversation(convId) {
    try {
      const resp = await fetch(CONV_API_URL + '?id=' + encodeURIComponent(convId), {
        method: 'GET',
        credentials: 'same-origin',
        headers: getCsrfHeaders(false),
      });
      if (!resp.ok) return;
      const data = await resp.json();
      if (!data.conversation) return;

      activeConversationId = data.conversation.id;
      chatTitleEl.textContent = data.conversation.title || 'New Chat';
      clearMessagesDOM();

      const msgs = Array.isArray(data.messages) ? data.messages : [];
      if (msgs.length > 0) {
        msgs.forEach(function (m) {
          appendMessage(m.role, m.content, false, m.tool_calls || [], m.attachments || []);
        });
      }
      renderSidebar();
    } catch (_err) {
      // ignore
    }
  }

  async function renameConversation(convId, title) {
    try {
      const resp = await fetch(CONV_API_URL + '?id=' + encodeURIComponent(convId), {
        method: 'PATCH',
        credentials: 'same-origin',
        headers: getCsrfHeaders(true),
        body: JSON.stringify({ title: title }),
      });
      if (resp.ok) {
        if (convId === activeConversationId) {
          chatTitleEl.textContent = title;
        }
        await fetchConversations(false);
      }
    } catch (_err) {
      // ignore
    }
  }

  async function deleteConversation(convId) {
    try {
      const resp = await fetch(CONV_API_URL + '?id=' + encodeURIComponent(convId), {
        method: 'DELETE',
        credentials: 'same-origin',
        headers: getCsrfHeaders(false),
      });
      if (resp.ok) {
        if (convId === activeConversationId) {
          startNewChat();
        }
        await fetchConversations(false);
      }
    } catch (_err) {
      // ignore
    }
  }

  function startNewChat() {
    activeConversationId = null;
    chatTitleEl.textContent = 'New Chat';
    clearMessagesDOM();
    renderSidebar();
    inputEl.focus();
  }

  async function sendMessage(text) {
    const attachmentsToSend = pendingAttachments.slice();
    pendingAttachments = [];
    renderPendingAttachments();

    appendMessage('user', text, false, [], attachmentsToSend);
    setLoading(true);

    const bodyEl = appendMessage('assistant', '', false, []);
    const statusEl = document.createElement('div');
    statusEl.className = 'd-flex flex-wrap gap-1 mb-2';
    const contentEl = document.createElement('div');
    bodyEl.innerHTML = '';
    bodyEl.appendChild(statusEl);
    bodyEl.appendChild(contentEl);

    let streamedText = '';
    let finalToolCalls = [];
    const toolBadges = {};

    try {
      const response = await fetch(STREAM_API_URL, {
        method: 'POST',
        credentials: 'same-origin',
        headers: getCsrfHeaders(true),
        body: JSON.stringify({
          message: text,
          conversation_id: activeConversationId,
          attachments: attachmentsToSend,
        }),
      });

      if (!response.ok || !response.body) {
        const errData = await response.json().catch(function () {
          return { error: 'Request failed with HTTP ' + response.status };
        });
        bodyEl.parentElement.className = 'glpiai-bubble card bg-danger-lt border-danger shadow-sm';
        contentEl.textContent = errData.error || ('Request failed with HTTP ' + response.status);
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const frames = buffer.split('\n\n');
        buffer = frames.pop() || '';

        for (let f = 0; f < frames.length; f++) {
          const lines = frames[f].split('\n');
          for (let l = 0; l < lines.length; l++) {
            const line = lines[l];
            if (!line.startsWith('data: ')) continue;
            let ev = null;
            try {
              ev = JSON.parse(line.slice(6));
            } catch (_e) {
              continue;
            }
            if (!ev || !ev.type) continue;

            if (ev.type === 'meta') {
              if (ev.conversation_id) activeConversationId = ev.conversation_id;
              if (ev.title) chatTitleEl.textContent = ev.title;
            } else if (ev.type === 'tool_start') {
              const badge = document.createElement('span');
              badge.className = 'badge bg-azure-lt';
              badge.textContent = 'Running ' + ev.name + '...';
              statusEl.appendChild(badge);
              toolBadges[ev.name] = badge;
              scrollToBottom();
            } else if (ev.type === 'tool_end') {
              const badge = toolBadges[ev.name];
              if (badge) {
                badge.className = ev.ok ? 'badge bg-green-lt' : 'badge bg-red-lt';
                badge.textContent = (ev.ok ? '✓ ' : '✗ ') + ev.name;
              }
            } else if (ev.type === 'delta') {
              streamedText += ev.content || '';
              contentEl.innerHTML = renderMarkdown(streamedText);
              scrollToBottom();
            } else if (ev.type === 'done') {
              if (ev.conversation_id) activeConversationId = ev.conversation_id;
              if (ev.title) chatTitleEl.textContent = ev.title;
              finalToolCalls = Array.isArray(ev.tool_calls) ? ev.tool_calls : [];
              const finalReply = ev.reply || streamedText || '(Empty response)';
              contentEl.innerHTML = renderMarkdown(finalReply);
              enhanceRichBlocks(contentEl);
              statusEl.remove();
              const drawer = renderToolCallsDrawer(finalToolCalls);
              if (drawer) {
                bodyEl.appendChild(drawer);
              }
              scrollToBottom();
            } else if (ev.type === 'error') {
              bodyEl.parentElement.className = 'glpiai-bubble card bg-danger-lt border-danger shadow-sm';
              contentEl.textContent = ev.error || 'Streaming error.';
            }
          }
        }
      }

      await fetchConversations(false);
    } catch (err) {
      bodyEl.parentElement.className = 'glpiai-bubble card bg-danger-lt border-danger shadow-sm';
      contentEl.textContent = 'Network error: ' + (err && err.message ? err.message : String(err));
    } finally {
      setLoading(false);
      inputEl.focus();
    }
  }

  formEl.addEventListener('submit', function (e) {
    e.preventDefault();
    if (isLoading) return;
    let text = inputEl.value.trim();
    if (!text && pendingAttachments.length === 0) return;
    if (!text) text = 'Attached file(s)';
    inputEl.value = '';
    sendMessage(text);
  });

  if (attachBtn && fileInputEl) {
    attachBtn.addEventListener('click', function () {
      fileInputEl.click();
    });
    fileInputEl.addEventListener('change', function () {
      Array.from(fileInputEl.files || []).forEach(uploadImageFile);
      fileInputEl.value = '';
    });
  }

  inputEl.addEventListener('paste', function (e) {
    const items = (e.clipboardData && e.clipboardData.items) ? Array.from(e.clipboardData.items) : [];
    items.forEach(function (item) {
      if (item.kind === 'file' && item.type.startsWith('image/')) {
        const f = item.getAsFile();
        if (f) uploadImageFile(f);
      }
    });
  });

  inputEl.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      formEl.dispatchEvent(new Event('submit', { cancelable: true }));
    }
  });

  newChatBtn.addEventListener('click', function () {
    startNewChat();
    sidebarEl.classList.remove('glpiai-sidebar-open');
  });

  if (sidebarToggleBtn) {
    sidebarToggleBtn.addEventListener('click', function () {
      sidebarEl.classList.toggle('glpiai-sidebar-open');
    });
  }

  document.querySelectorAll('.glpiai-starter').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (isLoading) return;
      const prompt = btn.getAttribute('data-prompt') || '';
      if (prompt) {
        sendMessage(prompt);
      }
    });
  });

  if (convSearchEl) {
    convSearchEl.addEventListener('input', function () {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(function () {
        searchQuery = convSearchEl.value.trim();
        fetchConversations(false);
      }, 250);
    });
  }

  fetchConversations(true);
})();
</script>
        <?php
        \Html::footer();

        return new Response((string) ob_get_clean());
    }
}

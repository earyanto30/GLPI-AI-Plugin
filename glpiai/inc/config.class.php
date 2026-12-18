<?php

declare(strict_types=1);

if (!defined('GLPI_ROOT')) {
    die("Sorry. You can't access this file directly");
}

class PluginGlpiaiConfig extends CommonDBTM
{
    public static string $rightname = 'config';

    /**
     * Get the database table name.
     *
     * @param string|null $classname
     * @return string
     */
    public static function getTable($classname = null): string
    {
        return 'glpi_plugin_glpiai_configs';
    }

    /**
     * Get localized type name.
     *
     * @param int $nb
     * @return string
     */
    public static function getTypeName($nb = 0): string
    {
        return __('AI Assistant Settings', 'glpiai');
    }

    /**
     * Get the Tabler icon class.
     *
     * @return string
     */
    public static function getIcon(): string
    {
        return 'ti ti-settings';
    }

    /**
     * Load the singleton configuration row from the database.
     *
     * @return array{id: int, backend_url: string, api_key: ?string, enable_db_write: int, enable_web_search: int}
     */
    public static function getConfig(): array
    {
        global $DB;

        $defaults = [
            'id'                => 1,
            'backend_url'       => 'http://localhost:8000/api/glpi-chat',
            'api_key'           => null,
            'enable_db_write'   => 1,
            'enable_web_search' => 1,
        ];

        $table = self::getTable();
        if (!$DB->tableExists($table)) {
            return $defaults;
        }

        $iterator = $DB->request([
            'FROM'  => $table,
            'ORDER' => 'id ASC',
            'LIMIT' => 1,
        ]);

        foreach ($iterator as $row) {
            return [
                'id'                => (int) $row['id'],
                'backend_url'       => (string) ($row['backend_url'] ?? $defaults['backend_url']),
                'api_key'           => $row['api_key'] !== null ? (string) $row['api_key'] : null,
                'enable_db_write'   => (int) ($row['enable_db_write'] ?? 1),
                'enable_web_search' => (int) ($row['enable_web_search'] ?? 1),
            ];
        }

        return $defaults;
    }

    /**
     * Update the configuration row in the database.
     *
     * @param array<string, mixed> $input
     * @return bool
     */
    public static function updateConfig(array $input): bool
    {
        global $DB;

        $table   = self::getTable();
        $current = self::getConfig();

        $backendUrl = trim((string) ($input['backend_url'] ?? ''));
        if ($backendUrl === '' || !filter_var($backendUrl, FILTER_VALIDATE_URL)) {
            Session::addMessageAfterRedirect(
                __('Please enter a valid HTTP or HTTPS Backend Webhook/API URL.', 'glpiai'),
                false,
                ERROR
            );
            return false;
        }

        $scheme = strtolower((string) parse_url($backendUrl, PHP_URL_SCHEME));
        if (!in_array($scheme, ['http', 'https'], true)) {
            Session::addMessageAfterRedirect(
                __('Backend Webhook/API URL must use the http or https scheme.', 'glpiai'),
                false,
                ERROR
            );
            return false;
        }

        if ($DB->tableExists($table) && !$DB->fieldExists($table, 'enable_web_search')) {
            $alter = "ALTER TABLE `{$table}` ADD COLUMN `enable_web_search` TINYINT(1) NOT NULL DEFAULT 1;";
            method_exists($DB, 'doQuery') ? $DB->doQuery($alter) : $DB->query($alter);
        }

        $enableDbWrite   = !empty($input['enable_db_write']) ? 1 : 0;
        $enableWebSearch = !empty($input['enable_web_search']) ? 1 : 0;

        $updateData = [
            'backend_url'       => $backendUrl,
            'enable_db_write'   => $enableDbWrite,
            'enable_web_search' => $enableWebSearch,
        ];

        if (!empty($input['clear_api_key'])) {
            $updateData['api_key'] = null;
        } elseif (isset($input['api_key']) && trim((string) $input['api_key']) !== '') {
            $updateData['api_key'] = trim((string) $input['api_key']);
        }

        $existing = $DB->request([
            'FROM'  => $table,
            'WHERE' => ['id' => $current['id']],
            'LIMIT' => 1,
        ]);

        if (count($existing) === 0) {
            $updateData['api_key'] = $updateData['api_key'] ?? null;
            return (bool) $DB->insert($table, $updateData);
        }

        return (bool) $DB->update($table, $updateData, ['id' => $current['id']]);
    }

    /**
     * Render the Tabler/Bootstrap settings form.
     *
     * @return void
     */
    public function showConfigForm(): void
    {
        global $CFG_GLPI;

        Session::checkRight('config', UPDATE);

        $config       = self::getConfig();
        $hasApiKey    = $config['api_key'] !== null && $config['api_key'] !== '';
        $pluginWebDir = method_exists('Plugin', 'getWebDir')
            ? Plugin::getWebDir('glpiai')
            : (($CFG_GLPI['root_doc'] ?? '') . '/plugins/glpiai');
        $formAction   = $pluginWebDir . '/front/config.form.php';

        echo '<div class="container-xl mt-3">';
        echo '  <div class="row justify-content-center">';
        echo '    <div class="col-lg-8">';
        echo '      <div class="card">';
        echo '        <div class="card-header">';
        echo '          <h3 class="card-title">';
        echo '            <i class="ti ti-robot me-2"></i>' . htmlspecialchars(__('AI Assistant Settings', 'glpiai'), ENT_QUOTES, 'UTF-8');
        echo '          </h3>';
        echo '        </div>';
        echo '        <form method="post" action="' . htmlspecialchars($formAction, ENT_QUOTES, 'UTF-8') . '">';
        echo '          <div class="card-body">';

        // Backend Webhook/API URL
        echo '            <div class="mb-3">';
        echo '              <label class="form-label required" for="glpiai_backend_url">'
            . htmlspecialchars(__('Backend Webhook/API URL', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</label>';
        echo '              <input type="url" class="form-control" id="glpiai_backend_url" name="backend_url" required'
            . ' maxlength="255" placeholder="http://localhost:8000/api/glpi-chat"'
            . ' value="' . htmlspecialchars($config['backend_url'], ENT_QUOTES, 'UTF-8') . '">';
        echo '              <small class="form-hint">'
            . htmlspecialchars(__('Server-side endpoint receiving proxied chat requests. Never exposed to the browser.', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</small>';
        echo '            </div>';

        // Backend API Key
        echo '            <div class="mb-3">';
        echo '              <label class="form-label" for="glpiai_api_key">'
            . htmlspecialchars(__('Backend API Key', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</label>';
        $placeholder = $hasApiKey
            ? __('Saved (leave blank to keep current key)', 'glpiai')
            : __('Enter Bearer API key (optional)', 'glpiai');
        echo '              <input type="password" class="form-control" id="glpiai_api_key" name="api_key"'
            . ' maxlength="255" autocomplete="new-password"'
            . ' placeholder="' . htmlspecialchars($placeholder, ENT_QUOTES, 'UTF-8') . '">';
        if ($hasApiKey) {
            echo '              <div class="form-check mt-2">';
            echo '                <input class="form-check-input" type="checkbox" id="glpiai_clear_api_key" name="clear_api_key" value="1">';
            echo '                <label class="form-check-label text-muted" for="glpiai_clear_api_key">'
                . htmlspecialchars(__('Clear saved API key', 'glpiai'), ENT_QUOTES, 'UTF-8')
                . '</label>';
            echo '              </div>';
        }
        echo '              <small class="form-hint">'
            . htmlspecialchars(__('Sent as Authorization: Bearer <api_key> from the GLPI server.', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</small>';
        echo '            </div>';

        // Allow AI Database Write Actions
        echo '            <div class="mb-3">';
        echo '              <label class="form-check form-switch">';
        echo '                <input type="hidden" name="enable_db_write" value="0">';
        echo '                <input class="form-check-input" type="checkbox" name="enable_db_write" value="1"'
            . ($config['enable_db_write'] === 1 ? ' checked' : '') . '>';
        echo '                <span class="form-check-label">'
            . htmlspecialchars(__('Allow AI Database Write Actions', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</span>';
        echo '              </label>';
        echo '              <small class="form-hint">'
            . htmlspecialchars(__('Forwarded to the AI backend to control whether write/mutation actions are permitted.', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</small>';
        echo '            </div>';

        // Allow Web Search
        echo '            <div class="mb-3">';
        echo '              <label class="form-check form-switch">';
        echo '                <input type="hidden" name="enable_web_search" value="0">';
        echo '                <input class="form-check-input" type="checkbox" name="enable_web_search" value="1"'
            . ($config['enable_web_search'] === 1 ? ' checked' : '') . '>';
        echo '                <span class="form-check-label">'
            . htmlspecialchars(__('Allow Web Search (GLPI / IT Troubleshooting)', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</span>';
        echo '              </label>';
        echo '              <small class="form-hint">'
            . htmlspecialchars(__('Allows users to toggle DuckDuckGo web search in the chat composer for GLPI/IT documentation and troubleshooting.', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</small>';
        echo '            </div>';

        echo '          </div>';
        echo '          <div class="card-footer text-end">';
        echo '            <button type="submit" name="update" value="1" class="btn btn-primary">';
        echo '              <i class="ti ti-device-floppy me-1"></i>' . htmlspecialchars(__('Save', 'glpiai'), ENT_QUOTES, 'UTF-8');
        echo '            </button>';
        // Allow Web Search
        echo '            <div class="mb-3">';
        echo '              <label class="form-check form-switch">';
        echo '                <input type="hidden" name="enable_web_search" value="0">';
        echo '                <input class="form-check-input" type="checkbox" name="enable_web_search" value="1"'
            . ($config['enable_web_search'] === 1 ? ' checked' : '') . '>';
        echo '                <span class="form-check-label">'
            . htmlspecialchars(__('Allow Web Search (GLPI / IT Troubleshooting)', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</span>';
        echo '              </label>';
        echo '              <small class="form-hint">'
            . htmlspecialchars(__('Allows users to toggle DuckDuckGo web search in the chat composer for GLPI/IT documentation and troubleshooting.', 'glpiai'), ENT_QUOTES, 'UTF-8')
            . '</small>';
        echo '            </div>';

        echo '          </div>';
        Html::closeForm();
        echo '      </div>';
        echo '    </div>';
        echo '  </div>';
        echo '</div>';
    }
}

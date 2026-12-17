<?php

declare(strict_types=1);

define('PLUGIN_GLPIAI_VERSION', '1.0.0');
define('PLUGIN_GLPIAI_MIN_GLPI', '10.0.0');
define('PLUGIN_GLPIAI_MAX_GLPI', '12.99.99');

/**
 * Initialize plugin hooks.
 *
 * @return void
 */
function plugin_init_glpiai(): void
{
    global $PLUGIN_HOOKS;

    $PLUGIN_HOOKS['csrf_compliant']['glpiai'] = true;

    if (!Plugin::isPluginActive('glpiai')) {
        return;
    }

    if (Session::getLoginUserID()) {
        if (
            isset($_SESSION['glpimenu']['glpiai']['default'])
            && $_SESSION['glpimenu']['glpiai']['default'] !== '/plugins/glpiai/chat'
        ) {
            unset($_SESSION['glpimenu']);
        }
        $PLUGIN_HOOKS['menu_toadd']['glpiai'] = [
            'glpiai' => [PluginGlpiaiMenu::class],
        ];
    }

    if (Session::haveRight('config', UPDATE)) {
        $PLUGIN_HOOKS['config_page']['glpiai'] = 'front/config.form.php';
    }
}

/**
 * Plugin metadata and version requirements.
 *
 * @return array<string, mixed>
 */
function plugin_version_glpiai(): array
{
    return [
        'name'         => 'AI Assistant',
        'version'      => PLUGIN_GLPIAI_VERSION,
        'author'       => 'GLPI AI Plugin',
        'license'      => 'GPLv3+',
        'homepage'     => 'https://glpi-project.org',
        'requirements' => [
            'glpi' => [
                'min' => PLUGIN_GLPIAI_MIN_GLPI,
                'max' => PLUGIN_GLPIAI_MAX_GLPI,
            ],
            'php' => [
                'min'  => '8.0',
                'exts' => [
                    'curl' => ['required' => true],
                    'json' => ['required' => true],
                ],
            ],
        ],
    ];
}

/**
 * Check plugin prerequisites before installation.
 *
 * @return bool
 */
function plugin_glpiai_check_prerequisites(): bool
{
    if (!extension_loaded('curl')) {
        echo 'The PHP cURL extension is required.';
        return false;
    }

    if (!extension_loaded('json')) {
        echo 'The PHP JSON extension is required.';
        return false;
    }

    return true;
}

/**
 * Check plugin configuration.
 *
 * @param bool $verbose
 * @return bool
 */
function plugin_glpiai_check_config(bool $verbose = false): bool
{
    return true;
}

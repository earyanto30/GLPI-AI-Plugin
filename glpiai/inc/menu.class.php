<?php

declare(strict_types=1);

if (!defined('GLPI_ROOT')) {
    die("Sorry. You can't access this file directly");
}

class PluginGlpiaiMenu extends CommonGLPI
{
    /**
     * Get the localized menu name.
     *
     * @param int $nb
     * @return string
     */
    public static function getMenuName($nb = 0): string
    {
        return __('AI Assistant', 'glpiai');
    }

    /**
     * Get the Tabler icon class for the top-level sidebar menu.
     *
     * @return string
     */
    public static function getIcon(): string
    {
        return 'ti ti-robot';
    }

    /**
     * Build the top-level menu and submenu entries.
     *
     * @return array<string, mixed>|false
     */
    public static function getMenuContent()
    {
        if (!Session::getLoginUserID()) {
            return false;
        }

        $menu = [
            'is_multi_entries' => true,
            'title'            => self::getMenuName(),
            'default'          => '/plugins/glpiai/chat',
            'icon'             => self::getIcon(),
            'chat'             => [
                'title' => __('Chat', 'glpiai'),
                'page'  => '/plugins/glpiai/chat',
                'icon'  => 'ti ti-message-chatbot',
            ],
        ];

        if (Session::haveRight('config', UPDATE)) {
            $menu['config'] = [
                'title' => __('Settings', 'glpiai'),
                'page'  => '/plugins/glpiai/front/config.form.php',
                'icon'  => 'ti ti-settings',
            ];
        }

        return $menu;
    }
}

<?php

declare(strict_types=1);

if (!defined('GLPI_ROOT')) {
    include('../../../inc/includes.php');
}

Session::checkRight('config', UPDATE);

if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['update'])) {
    if (PluginGlpiaiConfig::updateConfig($_POST)) {
        Session::addMessageAfterRedirect(
            __('AI Assistant settings updated successfully.', 'glpiai'),
            false,
            INFO
        );
    }
    Html::back();
}

Html::header(
    __('AI Assistant - Settings', 'glpiai'),
    $_SERVER['PHP_SELF'] ?? '',
    'glpiai',
    'config'
);

$config = new PluginGlpiaiConfig();
$config->showConfigForm();

Html::footer();

<?php

declare(strict_types=1);

/**
 * Install plugin database schema and seed default config row.
 *
 * @return bool
 */
function plugin_glpiai_install(): bool
{
    global $DB;

    $table = 'glpi_plugin_glpiai_configs';

    if (!$DB->tableExists($table)) {
        $charset   = method_exists('DBConnection', 'getDefaultCharset') ? DBConnection::getDefaultCharset() : 'utf8mb4';
        $collation = method_exists('DBConnection', 'getDefaultCollation') ? DBConnection::getDefaultCollation() : 'utf8mb4_unicode_ci';

        $sql = "CREATE TABLE `{$table}` (
            `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
            `backend_url` VARCHAR(255) NOT NULL DEFAULT 'http://localhost:8000/api/glpi-chat',
            `api_key` VARCHAR(255) NULL DEFAULT NULL,
            `enable_db_write` TINYINT(1) NOT NULL DEFAULT 1,
            `enable_web_search` TINYINT(1) NOT NULL DEFAULT 1,
            PRIMARY KEY (`id`)
        ) ENGINE=InnoDB DEFAULT CHARSET={$charset} COLLATE={$collation} ROW_FORMAT=DYNAMIC;";

        $result = method_exists($DB, 'doQuery') ? $DB->doQuery($sql) : $DB->query($sql);
        if (!$result) {
            return false;
        }
    } elseif (!$DB->fieldExists($table, 'enable_web_search')) {
        $alter = "ALTER TABLE `{$table}` ADD COLUMN `enable_web_search` TINYINT(1) NOT NULL DEFAULT 1;";
        method_exists($DB, 'doQuery') ? $DB->doQuery($alter) : $DB->query($alter);
    }

    $iterator = $DB->request([
        'FROM'  => $table,
        'LIMIT' => 1,
    ]);

    if (count($iterator) === 0) {
        $DB->insert($table, [
            'backend_url'       => 'http://localhost:8000/api/glpi-chat',
            'api_key'           => null,
            'enable_db_write'   => 1,
            'enable_web_search' => 1,
        ]);
    }

    return true;
}

/**
 * Uninstall plugin database schema.
 *
 * @return bool
 */
function plugin_glpiai_uninstall(): bool
{
    global $DB;

    $table = 'glpi_plugin_glpiai_configs';

    if ($DB->tableExists($table)) {
        $sql = "DROP TABLE IF EXISTS `{$table}`;";
        $result = method_exists($DB, 'doQuery') ? $DB->doQuery($sql) : $DB->query($sql);
        if (!$result) {
            return false;
        }
    }

    return true;
}

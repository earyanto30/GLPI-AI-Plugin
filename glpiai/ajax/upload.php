<?php

declare(strict_types=1);

if (!defined('GLPI_ROOT')) {
    include('../../../inc/includes.php');
}

header('Content-Type: application/json; charset=UTF-8');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['error' => 'Method Not Allowed. Use POST.']);
    exit;
}

if (!Session::getLoginUserID()) {
    http_response_code(401);
    echo json_encode(['error' => 'Authentication required.']);
    exit;
}

Session::checkLoginUser();

if (!class_exists('Glpi\\Http\\CsrfChecker')) {
    $csrfToken = $_SERVER['HTTP_X_GLPI_CSRF_TOKEN'] ?? ($_POST['_glpi_csrf_token'] ?? '');
    if (!is_string($csrfToken) || $csrfToken === '' || !Session::validateCSRF(['_glpi_csrf_token' => $csrfToken], true)) {
        http_response_code(403);
        echo json_encode(['error' => 'Invalid or missing CSRF token.']);
        exit;
    }
}

if (!isset($_FILES['file']) || !is_array($_FILES['file'])) {
    http_response_code(400);
    echo json_encode(['error' => 'No file uploaded.']);
    exit;
}

$file = $_FILES['file'];
if (($file['error'] ?? UPLOAD_ERR_NO_FILE) !== UPLOAD_ERR_OK) {
    http_response_code(400);
    echo json_encode(['error' => 'File upload failed with error code ' . (int) ($file['error'] ?? -1)]);
    exit;
}

$maxBytes = 20 * 1024 * 1024;
$size     = (int) ($file['size'] ?? 0);
if ($size <= 0 || $size > $maxBytes) {
    http_response_code(400);
    echo json_encode(['error' => 'File must be between 1 byte and 20 MB.']);
    exit;
}

$tmpPath = (string) ($file['tmp_name'] ?? '');
if ($tmpPath === '' || !is_uploaded_file($tmpPath)) {
    http_response_code(400);
    echo json_encode(['error' => 'Invalid uploaded file.']);
    exit;
}

$finfo = finfo_open(FILEINFO_MIME_TYPE);
$mime  = $finfo ? (string) finfo_file($finfo, $tmpPath) : '';
if ($finfo) {
    finfo_close($finfo);
}

$allowedMimes = [
    'image/png'       => 'png',
    'image/jpeg'      => 'jpg',
    'image/gif'       => 'gif',
    'image/webp'      => 'webp',
    'application/pdf' => 'pdf',
];

if (!isset($allowedMimes[$mime])) {
    http_response_code(400);
    echo json_encode(['error' => 'Unsupported file type. Allowed: PNG, JPEG, GIF, WEBP, PDF.']);
    exit;
}

$ext      = $allowedMimes[$mime];
$origName = basename((string) ($file['name'] ?? 'image.' . $ext));
$baseName = preg_replace('/[^a-zA-Z0-9._-]/', '_', pathinfo($origName, PATHINFO_FILENAME));
$baseName = trim((string) $baseName, '._-');
if ($baseName === '') {
    $baseName = 'image';
}
$safeName = substr($baseName, 0, 80) . '.' . $ext;

$prefix   = uniqid('glpiai_', true) . '_';
$destName = $prefix . $safeName;
$destPath = GLPI_UPLOAD_DIR . '/' . $destName;

if (!is_dir(GLPI_UPLOAD_DIR)) {
    @mkdir(GLPI_UPLOAD_DIR, 0775, true);
}

if (!move_uploaded_file($tmpPath, $destPath)) {
    http_response_code(500);
    echo json_encode(['error' => 'Failed to store uploaded image in GLPI upload directory.']);
    exit;
}

$doc   = new Document();
$docId = $doc->add([
    'name'             => $safeName,
    'entities_id'      => (int) ($_SESSION['glpiactive_entity'] ?? 0),
    'upload_file'      => $destName,
    '_prefix_filename' => [$prefix],
]);

if (!$docId) {
    @unlink($destPath);
    http_response_code(500);
    echo json_encode(['error' => 'Failed to register image as a GLPI Document.']);
    exit;
}

global $CFG_GLPI;
$previewUrl = ($CFG_GLPI['root_doc'] ?? '') . '/front/document.send.php?docid=' . (int) $docId;

echo json_encode([
    'document_id' => (int) $docId,
    'filename'    => $safeName,
    'mime'        => $mime,
    'size'        => $size,
    'preview_url' => $previewUrl,
], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);

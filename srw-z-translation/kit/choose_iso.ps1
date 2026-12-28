# Windows Forms ISO picker for INSTALUJ_HD.bat.
# This script only selects a path; it never reads or modifies the ISO.
Add-Type -AssemblyName System.Windows.Forms

$dialog = New-Object System.Windows.Forms.OpenFileDialog
$dialog.Title = 'Wybierz obraz ISO SRW Z'
$dialog.Filter = 'Obrazy ISO (*.iso)|*.iso|Wszystkie pliki (*.*)|*.*'
$dialog.CheckFileExists = $true
$dialog.CheckPathExists = $true
$dialog.Multiselect = $false
$dialog.RestoreDirectory = $true

try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    if ($dialog.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        [Console]::WriteLine($dialog.FileName)
    }
}
finally {
    $dialog.Dispose()
}

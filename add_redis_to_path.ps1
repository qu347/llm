$currentUserPath = [Environment]::GetEnvironmentVariable('Path', 'User')
Write-Host "Current User PATH: $currentUserPath"
if ($currentUserPath -notlike '*D:\redis*') {
    $newPath = $currentUserPath + ';D:\redis'
    [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
    Write-Host "SUCCESS: D:\redis has been added to User PATH"
    Write-Host "Please restart your terminal for changes to take effect."
} else {
    Write-Host "SKIP: D:\redis is already in User PATH"
}
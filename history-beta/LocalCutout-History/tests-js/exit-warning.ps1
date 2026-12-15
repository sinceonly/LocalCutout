param([string]$Launcher)
$ErrorActionPreference='Stop'
Add-Type -TypeDefinition @'
namespace System.Windows.Forms {
 public enum MessageBoxButtons {YesNo}
 public enum MessageBoxIcon {Question}
 public enum MessageBoxDefaultButton {Button2}
 public enum DialogResult {No,Yes}
 public static class MessageBox {
  public static string LastMessage;
  public static DialogResult Show(string message,string title,MessageBoxButtons b,MessageBoxIcon i,MessageBoxDefaultButton d) {LastMessage=message;return DialogResult.No;}
 }
}
'@
$t=$null;$e=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile($Launcher,[ref]$t,[ref]$e)
$definition=$ast.Find({param($a) $a -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -eq 'RequestQuit'},$true)
. ([scriptblock]::Create($definition.Extent.Text))
function Invoke-RestMethod { return @{version='1.5.0-gpu-beta5';active_batches=1;active_downloads=0} }
$open=[pscustomobject]@{Enabled=$true}
$url='http://test'
$script:quitting=$false
foreach ($phase in @('downloading','error','web_ready')) {
 $script:lastPhase=$phase
 RequestQuit
 if (-not [System.Windows.Forms.MessageBox]::LastMessage.Contains('抠图任务或结果下载')) { throw "No active-task warning during $phase" }
}
'3 exit warning scenarios passed'

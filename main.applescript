property supportedRates : {"23.98", "24", "25", "29.97", "30", "50", "59.94", "60"}

on run
	set pickedFiles to choose file with prompt "选择一个或多个 SRT 字幕文件" of type {"srt"} with multiple selections allowed
	my convertFiles(pickedFiles)
end run

on open droppedFiles
	my convertFiles(droppedFiles)
end open

on convertFiles(inputFiles)
	set rateChoice to choose from list supportedRates with prompt "选择项目帧率" default items {"25"} OK button name "转换" cancel button name "取消"
	if rateChoice is false then return
	set frameRate to item 1 of rateChoice
	set helperPath to POSIX path of (path to resource "srt2fcpxml.py")
	set convertedCount to 0
	set failedNames to {}
	
	repeat with inputFile in inputFiles
		set inputPath to POSIX path of inputFile
		if inputPath ends with ".srt" or inputPath ends with ".SRT" then
			try
				do shell script "/usr/bin/python3 " & quoted form of helperPath & " -srt " & quoted form of inputPath & " -fd " & quoted form of frameRate & " -width 1920 -height 1080"
				set convertedCount to convertedCount + 1
			on error errorMessage
				set end of failedNames to (name of (info for inputFile)) & "：" & errorMessage
			end try
		end if
	end repeat
	
	if (count of failedNames) is 0 then
		display dialog "转换完成：" & convertedCount & " 个文件" & return & "FCPXML 已保存在原 SRT 所在文件夹。" buttons {"好"} default button "好" with icon note
	else
		set AppleScript's text item delimiters to return
		set failedText to failedNames as text
		set AppleScript's text item delimiters to ""
		display dialog "已完成 " & convertedCount & " 个，以下文件失败：" & return & failedText buttons {"好"} default button "好" with icon caution
	end if
end convertFiles


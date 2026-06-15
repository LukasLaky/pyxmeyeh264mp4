# pyxmeyeh264mp4
xmeye h264/h265 to mp4 container video conversion with sound.

# install and use

Make sure that you have python v3 and ffmpeg installed. OS independend of course. 

Convert video using command:

```xmeye_xhm2h264_merge.py -i "c:\Program Files (x86)\VMS\data\users\admin\downloads\camera_20260508_122505.h264" -o output.mp4 --merge```

This will produce camera_20260508_122505.mp4 in the current working directory. Video stream will be copy. Sound converted to Vorbis.

```xmeye_xhm2h264_merge.py -i "c:\Program Files (x86)\VMS\data\users\admin\downloads\*.h264" -o merged.mp4 --merge```

This will produce merged.mp4 in the current working directory of wildcard set of input files - good to use if you export bunch of recorded videos from Xmeye VMS. Video stream will be copy.Sound converted to Vorbis.

```xmeye_xhm2h264_merge.py -i "c:\Program Files (x86)\VMS\data\users\admin\downloads\*.h264" -o merged.mp4 --merge --h264```

Same as above, but convert result to h264 format.

Based on  https://github.com/angrycoding/xmh264mp4 , converted to python with AI.

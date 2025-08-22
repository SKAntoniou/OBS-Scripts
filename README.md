# OBS-Scripts
Scripts to fix OBS Behaviour or make it better

## All in One Start Up Script (obs-startup-reconnect-devices.py)

So far, I have only found the need to attach audio devices and monitors. If you find any other used devices/use cases let me know.

Firstly, you will need to edit the top of the file with the audio device details and monitor details. You can find these details written in the dropdown list when assigning a device to a source.

This script will then search for these devices every few seconds and the script won't end until all the devices you specified are attached.

I will have OBS Autorun as soon as I log in, and the audio devices won't be loaded yet. OBS won't check if the device has been loaded after boot, so this fixes that.


## Start Up Script (obs-startup-reconnect-audio-only.py)

This is a simpler version of the first one that only does audio. The first one will work if you leave the monitor array blank, but for simplicity, I am including it.

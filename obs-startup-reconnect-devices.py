# To make sure python gets run correctly - Edit the user.ini file at C:\Users\SKAnt\AppData\Roaming\obs-studio to version 3.12, currently 3.13 is out but is not supported by OBS

import obspython as obs
import subprocess

# Define the OBS device/source names & corresponding system names (Windows names)
audio_names = [
    {"obs": "My MIC", "windows": "Wave Link MicrophoneFX (Elgato Virtual Audio)"},
    {"obs": "SFX Audio", "windows": "Wave Link SFX (Elgato Virtual Audio)"},
    {"obs": "System Audio", "windows": "Wave Link System (Elgato Virtual Audio)"},
    {"obs": "VOIP Audio", "windows": "Wave Link Voice Chat (Elgato Virtual Audio)"},
    {"obs": "Game Audio", "windows": "Wave Link Game (Elgato Virtual Audio)"},
]

monitor_names = [
    {"obs": "Display Capture", "friendly_name": "VG248", "resolution": "1920x1080", "coordinates": "0,0"},
    {"obs": "Display Capture 2", "friendly_name": "C24F390", "resolution": "1920x1080", "coordinates": "1921,-932"}
]

# Function to get PNPDeviceID from PowerShell
def get_device_id(device_name):
    command = [
        'powershell',
        '-NoProfile',
        '-Command',
        f"Get-WmiObject Win32_PnPEntity | Where-Object {{ $_.Name -eq '{device_name}' }} | Select-Object -ExpandProperty PNPDeviceID"
    ]

    result = subprocess.run(command, capture_output=True, text=True, shell=False)
    
    if result.stdout.strip():
        device_id = result.stdout.strip()
        return device_id.replace("SWD\\MMDEVAPI\\", "").lower()  # Remove the prefix
    else:
        obs.script_log(obs.LOG_INFO, f"Warning: No device ID found for {device_name}")
        return None

# Function to get monitor ID in OBS format by friendly name, resolution, and coordinates
# Uses subprocess to call PowerShell inline, no external scripts required

def get_monitor_id(friendly_name, resolution, coordinates):
    obs.script_log(obs.LOG_INFO, f"get_monitor_id called with: {friendly_name}, {resolution}, {coordinates}")
    ps_script = rf'''
    $ErrorActionPreference = 'Stop';
    Add-Type -AssemblyName System.Windows.Forms;
    $monitors = Get-WmiObject -Namespace root\wmi -Class WmiMonitorID;
    $activeMonitors = Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorConnectionParams | Where-Object {{ $_.Active -eq $true }};
    $monitorDevices = Get-PnpDevice -Class Monitor;
    $screens = [System.Windows.Forms.Screen]::AllScreens;
    $videoController = Get-WmiObject Win32_VideoController | Where-Object {{ $_.VideoProcessor -ne $null }} | Select-Object -First 1;

    foreach ($monitor in $monitors) {{
        $nameBytes = $monitor.UserFriendlyName;
        $name = ([System.Text.Encoding]::ASCII.GetString($nameBytes)).Trim([char]0);
        if ($name -match '{friendly_name}') {{
            $instanceNameBase = $monitor.InstanceName -replace '_\d+$';
            $matchingDevices = @($monitorDevices | Where-Object {{ $_.DeviceID -eq $instanceNameBase }});

            foreach ($device in $matchingDevices) {{
                if ($device.Status -eq 'OK') {{
                    $devicePath = $device.DeviceID;
                    $actualResolution = "$($videoController.CurrentHorizontalResolution)x$($videoController.CurrentVerticalResolution)";
                    if ($actualResolution -ne '{resolution}') {{ continue }}

                    $found = $false;
                    if ('{coordinates}' -eq '0,0') {{
                        $matchingScreen = $screens | Where-Object {{ $_.Primary }};
                        if ($matchingScreen) {{ $found = $true }}
                    }}

                    if (-not $found) {{
                        foreach ($screen in $screens) {{
                            $currentPosition = "$($screen.Bounds.X),$($screen.Bounds.Y)";
                            if ($currentPosition -eq '{coordinates}') {{
                                $matchingScreen = $screen;
                                $found = $true;
                                break;
                            }}
                        }}
                    }}
                    if (-not $found) {{ continue }}

                    $displayInterfaceGuid = 'GUID_PLACEHOLDER';

                    # Split devicePath into friendly part and ID part
                    $parts = ($devicePath -replace '^DISPLAY\\', '') -split '\\'
                    $friendlyPart = $parts[0]  # Keep original case

                    # Split ID part into everything before UID and UID itself
                    $idParts = $parts[1] -split '&UID'
                    $beforeUID = $idParts[0].ToLower()        # Lowercase only the first part
                    $uidPart = 'UID' + $idParts[1]           # Keep original UID casing

                    $idPart = "$beforeUID&$uidPart"

                    # Build the OBS-compatible monitor ID
                    $formattedPath = "\\?\DISPLAY#$friendlyPart#$idPart#$displayInterfaceGuid"

                    Write-Output $formattedPath
                    return
                }}
            }}
        }}
    }}
    '''

    # Use single braces instead of double
    ps_script = ps_script.replace('GUID_PLACEHOLDER', '{e6f07b5f-ee97-4a90-b076-33f57bf4eaa7}')
    command = [
        'powershell',
        '-NoProfile',
        '-Command',
        ps_script
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, shell=False, timeout=10)
        obs.script_log(obs.LOG_INFO, f"PowerShell stdout (Monitor ID): {result.stdout.strip()}")
        obs.script_log(obs.LOG_INFO, f"PowerShell stderr (Errors): {result.stderr.strip()}")
        output = result.stdout.strip()
        return output
    except Exception as e:
        obs.script_log(obs.LOG_INFO, f"Exception running PowerShell: {e}")
        return None


# Attach audio devices to the corresponding sources
def attach_devices():
    sources = obs.obs_enum_sources()

    if sources is None:
        obs.script_log(obs.LOG_INFO, "No sources found in OBS.")
        return False

    all_attached = True  # Flag to track success

    for source in sources:
        source_name = obs.obs_source_get_name(source)

        # Attach audio devices
        for val in audio_names:
            if source_name == val["obs"]:
                settings = obs.obs_source_get_settings(source)
                settings_name = "device_id"  # OBS uses this for audio device sources

                # Get the device ID dynamically
                device_id = get_device_id(val["windows"])

                if not device_id:
                    obs.script_log(obs.LOG_INFO, f"Skipping {source_name}, no device ID found.")
                    all_attached = False
                    continue

                # If the current device is already set, skip
                current_device = obs.obs_data_get_string(settings, settings_name)
                if current_device == device_id:
                    obs.script_log(obs.LOG_INFO, f"{source_name} is already set to {device_id}")
                    continue

                # Set the new device
                obs.obs_data_set_string(settings, settings_name, device_id)
                obs.obs_source_update(source, settings)

                obs.script_log(obs.LOG_INFO, f"Attached {device_id} to {source_name}")

                obs.obs_data_release(settings)
                break  # Move to the next OBS source

        # Attach monitor devices (Display Capture)
        for mon in monitor_names:
            if source_name == mon["obs"]:
                settings = obs.obs_source_get_settings(source)
                monitor_id = get_monitor_id(mon["friendly_name"], mon["resolution"], mon["coordinates"])
                if not monitor_id:
                    obs.script_log(obs.LOG_INFO, f"Skipping {source_name}, no monitor ID found.")
                    all_attached = False
                    obs.obs_data_release(settings)
                    continue

                # If the current monitor is already set, skip
                current_monitor = obs.obs_data_get_string(settings, "monitor_id")
                if current_monitor == monitor_id:
                    obs.script_log(obs.LOG_INFO, f"{source_name} is already set to {monitor_id}")
                    obs.obs_data_release(settings)
                    continue

                # Set the new monitor
                obs.obs_data_set_string(settings, "monitor_id", monitor_id)
                obs.obs_source_update(source, settings)
                obs.script_log(obs.LOG_INFO, f"Attached monitor ID {monitor_id} to {source_name}")
                obs.obs_data_release(settings)
                break  # Move to the next OBS source

    obs.source_list_release(sources)
    return all_attached

# Retry device attachment using an OBS update callback
def script_update():
    try:
        if attach_devices():
            obs.script_log(obs.LOG_INFO, "All devices attached successfully.")
            obs.remove_current_callback(script_update)
        else:
            obs.script_log(obs.LOG_INFO, "Retrying device attachment...")
    except Exception as e:
        obs.script_log(obs.LOG_ERROR, f"Exception in script_update: {e}")


# OBS API entry point to load the script
def script_load(settings):
    obs.script_log(obs.LOG_INFO, "Script loaded. Attempting to attach audio devices.")
    obs.timer_add(script_update, 2000)  # Check every 2 seconds

# OBS API entry point to unload the script
def script_unload():
    obs.script_log(obs.LOG_INFO, "Script unloaded.")
    obs.timer_remove(script_update)  # Cleanup on unload

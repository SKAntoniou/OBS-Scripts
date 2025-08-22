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

# Function to get PNPDeviceID from PowerShell
def get_device_id(device_name):
    command = f'powershell -Command "& {{Get-WmiObject Win32_PnPEntity | Where-Object {{ $_.Name -eq \'{device_name}\' }} | Select-Object -ExpandProperty PNPDeviceID }}"'
    
    result = subprocess.run(command, capture_output=True, text=True, shell=True)
    
    if result.stdout.strip():
        device_id = result.stdout.strip()
        return device_id.replace("SWD\\MMDEVAPI\\", "").lower()  # Remove the prefix
    else:
        obs.script_log(obs.LOG_INFO, f"Warning: No device ID found for {device_name}")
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

    obs.source_list_release(sources)
    return all_attached

# Retry device attachment using an OBS update callback
def script_update():
    if attach_devices():
        obs.script_log(obs.LOG_INFO, "All devices attached successfully.")
        obs.remove_current_callback(script_update)  # Stop checking after success
    else:
        obs.script_log(obs.LOG_INFO, "Retrying device attachment...")

# OBS API entry point to load the script
def script_load(settings):
    obs.script_log(obs.LOG_INFO, "Script loaded. Attempting to attach audio devices.")
    obs.timer_add(script_update, 2000)  # Check every 2 seconds

# OBS API entry point to unload the script
def script_unload():
    obs.script_log(obs.LOG_INFO, "Script unloaded.")
    obs.timer_remove(script_update)  # Cleanup on unload

"""
VRCSystemStats
(c) 2022 Eiffelturm
"""

import time, os
from pythonosc import udp_client

from yaml import load
try:
    from yaml import CLoader as Loader
except ImportError:
    from yaml import Loader

import psutil
import gpustat

# OSC
import threading

from pythonosc import udp_client
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer

os.system("title " + os.path.basename(__file__).replace(".py", ""))

config = {
    'DisplayMaxCPUCore': True,
    'AMDMode': False,
    'DisplayCPU': True,
    'DisplayRAM': True,
    'DisplayGPUName': True,
    'DisplayTemperature': True,
    'DisplayFans': True,
    'DisplayPower': True,
    'Format': "CPU: {cpu}% | RAM: {ram}% | {gpu_name}: {temperature}C / Fans {fans} / {power}W",
    'AMDFormat': "CPU: {cpu}% | RAM: {ram}%",
    'Pause': False,
    'UseOSCQuery': True,
    'OSCControlPort': 9001,
}

print("[VRCSystemStats ©️ Eiffelturm] VRCSystemStats is now running")
print("Find more scripts and updates at https://cloud.gamingecke.space/s/OSCScripts | News and changelogs at https://social.gamingecke.space/@eiffelturm")

def sending():
    client = udp_client.SimpleUDPClient("127.0.0.1", 9000)
    while True:
        if config['Pause']:
            continue

        if config['DisplayMaxCPUCore'] is True:
            cpu = max(psutil.cpu_percent(percpu=True))
        else:
            cpu = psutil.cpu_percent()

        ram = psutil.virtual_memory().percent

        if config['AMDMode'] is False:
            
            try:
                gpu = gpustat.new_query().jsonify()['gpus'][0]
            except FileNotFoundError:
                print("[VRCSystemStats] NVML Error: If you have an AMD graphics card, enable AMDMode in the config.")
            
            gpu_name = ' '.join(gpu['name'].split(' ')[2:4])
            temperature = gpu['temperature.gpu']
            power = gpu['power.draw']
            fans = gpu['fan.speed']

            if fans is None:
                fans = "incognito"
            else:
                fans = f"{fans}%"

            system_stats = config['Format'].format(cpu=cpu, ram=ram, gpu_name=gpu_name, temperature=temperature, fans=fans, power=power)
        
        else:
            system_stats = config['AMDFormat'].format(cpu=cpu, ram=ram)
        
        print("[VRCSystemStats]", system_stats)
        client.send_message("/chatbox/input", (system_stats, True))
        time.sleep(1.5) # 1.5 seconds delay to update without flashing

class _NoopZeroconf():
    """Stand-in used to silence OSCQueryService.__del__ at interpreter exit."""
    def unregister_all_services(self):
        pass


class OSCServer():
    def __init__(self):
        global config
        self.oscquery = None
        self.dispatcher = Dispatcher()
        self.dispatcher.set_default_handler(self._def_osc_dispatch)

        for key in config.keys():
            self.dispatcher.map("/avatar/parameters/vrcosc-%s" % key, self._osc_updateconf)

        port = config['OSCControlPort']
        if config['UseOSCQuery']:
            port = self._setup_oscquery()

        self.server = None
        self.server_thread = None
        try:
            self.server = BlockingOSCUDPServer(("127.0.0.1", port), self.dispatcher)
        except OSError as e:
            print("[OSCThread] Unable to listen on port", port, "-", e)
            print("[OSCThread] Another OSC app is probably using that port. OSC avatar controls are disabled for this session.")
            print("[OSCThread] Change OSCControlPort in Tools/Config.yml to a free port to re-enable them.")
            return
        self.server_thread = threading.Thread(target=self._process_osc, daemon=True)

    def _setup_oscquery(self):
        """Advertise our endpoints over OSCQuery and pick a free UDP port.

        Returns the UDP port to listen on. Falls back to the configured
        OSCControlPort whenever OSCQuery is unavailable, so the script keeps
        working on a machine without tinyoscquery or without VRChat running.
        """
        global config
        try:
            from tinyoscquery.queryservice import OSCQueryService, OSCAccess
            from tinyoscquery.query import OSCQueryBrowser, OSCQueryClient
            from tinyoscquery.utility import get_open_tcp_port, get_open_udp_port
        except ImportError:
            print("[OSCQuery] tinyoscquery is not installed, falling back to OSCControlPort", config['OSCControlPort'])
            return config['OSCControlPort']

        try:
            osc_port = get_open_udp_port()
            http_port = get_open_tcp_port()
            self.oscquery = OSCQueryService("VRCSystemStats-%i" % osc_port, http_port, osc_port)
            print("[OSCQuery] Running on HTTP port", http_port, "and UDP port", osc_port)

            for key in config.keys():
                if isinstance(config[key], (str, int, float, bool)):
                    self.oscquery.advertise_endpoint("/avatar/parameters/vrcosc-%s" % key, config[key], OSCAccess.WRITEONLY_VALUE)

            browser = OSCQueryBrowser()
            time.sleep(2)
            service = browser.find_service_by_name("VRChat-Client")

            if service is not None:
                oscq = OSCQueryClient(service)
                for key in config.keys():
                    node = oscq.query_node("/avatar/parameters/vrcosc-%s" % key)
                    if node is not None:
                        print("[OSCQuery] Config", key, "->", node.value[0])
                        config[key] = node.value[0]

                print("[OSCQuery] Loaded values from VRChat!")
            else:
                print("[OSCQuery] VRChat client not found, using config file values")

            return osc_port
        except Exception as e:
            print("[OSCQuery] Setup failed:", e, "- falling back to OSCControlPort", config['OSCControlPort'])
            return config['OSCControlPort']

    def launch(self):
        if self.server_thread is not None:
            self.server_thread.start()

    def shutdown(self):
        if self.server is not None:
            self.server.shutdown()
        if self.oscquery is not None:
            try:
                self.oscquery._zeroconf.unregister_all_services()
            except Exception:
                pass
            try:
                self.oscquery.http_server.shutdown()
                self.oscquery.http_thread.join(timeout=2)
            except Exception:
                pass
            self.oscquery._zeroconf = _NoopZeroconf()
        if self.server_thread is not None:
            self.server_thread.join()

    def _osc_updateconf(self, address: str, *args):
        key = address.split("vrcosc-")[1]
        print("[OSCThread]", key, "is now", args[0])
        config[key] = args[0]

    def _def_osc_dispatch(self, address, *args):
        pass
        #print(f"{address}: {args}")

    def _process_osc(self):
        print("[OSCThread] Launching OSC server thread!")
        self.server.serve_forever()

def main():
    global config
    # Load config
    cfgfile = os.path.join(os.path.dirname(os.path.realpath(__file__)), "Tools", "Config.yml")
    if os.path.exists(cfgfile):
        print("[VRCSystemStats] Loading config from", cfgfile)
        with open(cfgfile, 'r', encoding="UTF-8") as f:
            config = load(f, Loader=Loader)

    send_thread = threading.Thread(target=sending)
    send_thread.start()

    osc = OSCServer()
    osc.launch()

    send_thread.join()

    if osc is not None:
        osc.shutdown()

if __name__ == "__main__":
    main()
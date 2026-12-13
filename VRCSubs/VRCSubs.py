"""
VRCSubs - A script to create "subtitles" for yourself using the VRChat textbox!
(c) 2022 CyberKitsune, Eiffelturm & other contributors.
"""

import queue, threading, datetime, os, time, textwrap
import speech_recognition as sr
import Translators

from speech_recognition import UnknownValueError, WaitTimeoutError, AudioData
from yaml import load
try:
    from yaml import CLoader as Loader
except ImportError:
    from yaml import Loader

# OSC
from pythonosc import udp_client
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer

os.system("title " + os.path.basename(__file__).replace(".py", ""))

print("[VRCSubs ©️ CyberKitsune, Eiffelturm and other contributors] VRCSubs is now running")
print("Find more scripts and updates at https://cloud.gamingecke.space/s/OSCScripts | News and changelogs at https://social.gamingecke.space/@eiffelturm")

config = {
    'FollowMicMute': True,
    'CapturedLanguage': "en-US",
    'LanguageMapping': ["en-US", "de-DE", "es-ES", "fr-FR", "it-IT", "ja-JP", "ko-KR", "ru-RU"],
    'EnableTranslation': False,
    'EnableSecondTranslation': False,
    'TranslateMethod': "Google",
    'TranslateToken': "",
    "TranslateTo": "en-US",
    "TranslateToSecond": "ja-JP",
    'TranslateInterumResults': True,
    'TranslationFormat': '{translation}',
    'SecondTranslationFormat': '{translation} / {second_translation}',
    'ExtraLogging': True,
    'RecognitionFormat': '[Recognized] {text}',
    'ShortTranslationFormat': '[Translation] {translation}',
    'ShortSecondTranslationFormat': '[Translation] {translation} | {second_translation}',
    'ShowChatbox': True,
    'EnableRateLimit': True,
    'AllowOSCControl': True,
    'Pause': False,
    'OSCControlPort': 9001,
    'UseOSCQuery': True,
}
state = {'selfMuted': False}
state_lock = threading.Lock()

r = sr.Recognizer()
audio_queue = queue.Queue()

def conv_langcode(langcode) -> str:
    langsplit = langcode.split('-')[0]
    if langsplit == "zh":
        if langcode == "zh-CN":
            return langcode
        return "zh-TW"
    if langsplit == "yue":
        return "zh-TW"

    return langsplit

'''
STATE MANAGEMENT
This should be thread safe
'''
def get_state(key):
    global state, state_lock
    state_lock.acquire()
    result = None
    if key in state:
        result = state[key]
    state_lock.release()
    return result

def set_state(key, value):
    global state, state_lock
    state_lock.acquire()
    state[key] = value
    state_lock.release()

'''
SOUND PROCESSING THREAD
'''
def process_sound():
    global audio_queue, r, config
    client = udp_client.SimpleUDPClient("127.0.0.1", 9000)
    current_text = ""
    last_text = ""
    last_disp_time = datetime.datetime.now()
    translator = None
    
    if config['ExtraLogging']:
        print("[ProcessThread] Starting audio processing!")
    while True:
        if config['EnableTranslation'] and translator is None:
            tclass = None
            if config['ExtraLogging']:
                print("[ProcessThread] Enabling Translation!")
            if config['TranslateMethod'] in Translators.registered_translators:
                tclass = Translators.registered_translators[config['TranslateMethod']]
            targs = config['TranslateToken']

            try:
                translator = tclass(targs)
            except Exception as e:
                if config['ExtraLogging']:
                    print("[ProcessThread] Unable to initalize translator!", e)
            
        
        ad, final = audio_queue.get()

        if config['FollowMicMute'] and get_state("selfMuted"):
            continue

        if config['Pause']:
            continue

        if config['ShowChatbox']:
            client.send_message("/chatbox/typing", (not final))

        if config['EnableTranslation'] and not config['TranslateInterumResults'] and not final:
            continue

        text = None
        
        time_now = datetime.datetime.now()
        difference = time_now - last_disp_time
        if difference.total_seconds() < 1 and not final:
            continue
        
        try:
            #client.send_message("/chatbox/typing", True)
            text = r.recognize_google(ad, language=config['CapturedLanguage'])
        except UnknownValueError:
            #client.send_message("/chatbox/typing", False)
            continue
        except TimeoutError:
            #client.send_message("/chatbox/typing", False)
            print("[ProcessThread] Timeout Error when recognizing speech!")
            continue
        except Exception as e:
            print("[ProcessThread] Exception!", e)
            #client.send_message("/chatbox/typing", False)
            continue

        text = text.replace(" Eifel ", " Eiffel ")

        current_text = text

        if last_text == current_text:
            continue

        last_text = current_text

        diff_in_milliseconds = difference.total_seconds() * 1000
        if diff_in_milliseconds < 1500:
            ms_to_sleep = 1500 - diff_in_milliseconds
            if config['EnableRateLimit'] and config['ExtraLogging']:
                print("[ProcessThread] Sending too many messages! Delaying by", (ms_to_sleep / 1000.0), "sec to not hit rate limit!")
            time.sleep(ms_to_sleep / 1000.0)

        if config['EnableTranslation'] and translator is not None and config['CapturedLanguage'] != config['TranslateTo']:
            try:
                origin = current_text
                translation = translator.translate(source_lang=config['CapturedLanguage'], target_lang=config['TranslateTo'], text=current_text)

                if config['EnableSecondTranslation'] and config['TranslateTo'] != config['TranslateToSecond']:
                    second_translation = translator.translate(source_lang=config['CapturedLanguage'], target_lang=config['TranslateToSecond'], text=current_text)
                    current_text = config['SecondTranslationFormat'].format(translation=translation, second_translation=second_translation, translation_language=conv_langcode(config['TranslateTo']).upper(), second_translation_language=conv_langcode(config['TranslateToSecond']).upper(), captured_language=config['CapturedLanguage'], text=text)
                else:
                    current_text = config['TranslationFormat'].format(translation=translation, translation_language=conv_langcode(config['TranslateTo']).upper(), captured_language=config['CapturedLanguage'], text=text)

                if config['ExtraLogging']:
                    # print(f"[ProcessThread] Recognized: {translation} ({origin} [%s->%s])" % (config['CapturedLanguage'], config['TranslateTo']))
                    print(f"[ProcessThread] Recognized: {translation} ({origin})")
                else:
                    # print("[Translation]", translation)
                    if config['EnableSecondTranslation'] and config['TranslateTo'] != config['TranslateToSecond']:
                        print(config['ShortSecondTranslationFormat'].format(translation=translation, second_translation=second_translation, translation_language=conv_langcode(config['TranslateTo']).upper(), second_translation_language=conv_langcode(config['TranslateToSecond']).upper(), captured_language=config['CapturedLanguage'], text=text))
                    else:
                        print(config['ShortTranslationFormat'].format(translation=translation, translation_language=conv_langcode(config['TranslateTo']).upper(), captured_language=config['CapturedLanguage'], text=text))
            
            except Exception as e:
                print("[] Translating ran into an error!", e)
        else:
            print(config['RecognitionFormat'].format(text=text))

        if config['ShowChatbox']:
            if len(current_text) > 144:
                current_text = textwrap.wrap(current_text, width=144)[-1]

            last_disp_time = datetime.datetime.now()

            client.send_message("/chatbox/input", [current_text, True])

'''
AUDIO COLLECTION THREAD
'''
def collect_audio():
    global audio_queue, r, config
    mic = sr.Microphone()
    if config['ExtraLogging']:
        print("[AudioThread] Starting audio collection!")
        did = mic.get_pyaudio().PyAudio().get_default_input_device_info()
        print("[AudioThread] Using", did.get('name'), "as Microphone!")
    with mic as source:
        audio_buf = None
        buf_size = 0
        while True:
            audio = None
            try:
                audio = r.listen(source, phrase_time_limit=1, timeout=0.1)
            except WaitTimeoutError:
                if audio_buf is not None:
                    audio_queue.put((audio_buf, True))
                    audio_buf = None
                    buf_size = 0
                continue

            if audio is not None:
                if audio_buf is None:
                    audio_buf = audio
                else:
                    buf_size += 1
                    if buf_size > 10:
                        audio_buf = audio
                        buf_size = 0
                    else:
                        audio_buf = AudioData(audio_buf.frame_data + audio.frame_data, audio.sample_rate, audio.sample_width)
                    
                audio_queue.put((audio_buf, False))
                   

'''
OSC BLOCK
TODO: This maybe should be bundled into a class
'''
OSC_PARAM_PREFIXES = ("vrcsub-", "vrcosc-")

def _param_key(address):
    """Extract the config key from an avatar parameter address.

    Accepts both the upstream "vrcsub-" prefix used by existing avatars and
    the fork's older "vrcosc-" prefix.
    """
    for prefix in OSC_PARAM_PREFIXES:
        if prefix in address:
            return address.split(prefix)[-1]
    return address.rsplit("/", 1)[-1]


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
        self.dispatcher.map("/avatar/parameters/MuteSelf", self._osc_muteself)

        for key in config.keys():
            for prefix in OSC_PARAM_PREFIXES:
                address = "/avatar/parameters/%s%s" % (prefix, key)
                if key in ['CapturedLanguage', 'TranslateTo', 'TranslateToSecond']:
                    self.dispatcher.map(address, self._osc_updatelang)
                else:
                    self.dispatcher.map(address, self._osc_updateconf)

        port = config['OSCControlPort']
        if config['UseOSCQuery']:
            port = self._setup_oscquery()

        self.server = None
        self.server_thread = None
        try:
            self.server = BlockingOSCUDPServer(("127.0.0.1", port), self.dispatcher)
        except OSError as e:
            print("[OSCThread] Unable to listen on port", port, "-", e)
            print("[OSCThread] Another OSC app is probably using that port. Mic-mute following and OSC avatar controls are disabled for this session.")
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
            self.oscquery = OSCQueryService("VRCSubs-%i" % osc_port, http_port, osc_port)
            print("[OSCQuery] Running on HTTP port", http_port, "and UDP port", osc_port)

            self.oscquery.advertise_endpoint("/avatar/parameters/MuteSelf", get_state('selfMuted'), OSCAccess.WRITEONLY_VALUE)
            for key in config.keys():
                if isinstance(config[key], (str, int, float, bool)):
                    for prefix in OSC_PARAM_PREFIXES:
                        self.oscquery.advertise_endpoint("/avatar/parameters/%s%s" % (prefix, key), config[key], OSCAccess.WRITEONLY_VALUE)

            browser = OSCQueryBrowser()
            time.sleep(2)
            service = browser.find_service_by_name("VRChat-Client")

            if service is not None:
                oscq = OSCQueryClient(service)
                mute_node = oscq.query_node("/avatar/parameters/MuteSelf")
                if mute_node is not None:
                    set_state('selfMuted', mute_node.value[0])

                for key in config.keys():
                    node = None
                    for prefix in OSC_PARAM_PREFIXES:
                        node = oscq.query_node("/avatar/parameters/%s%s" % (prefix, key))
                        if node is not None:
                            break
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

    def _osc_muteself(self, address: str, *args):
        if config['ExtraLogging']:
            print("[OSCThread] Mute is now", args[0])
        set_state("selfMuted", args[0])

    def _osc_updateconf(self, address: str, *args):
        key = _param_key(address)
        if config['ExtraLogging']:
            print("[OSCThread]", key, "is now", args[0])
        config[key] = args[0]

    def _osc_updatelang(self, address: str, language_int: int):
        key = _param_key(address)
        if config['ExtraLogging']:
            print("[OSCThread]", key, "is now", config['LanguageMapping'][language_int])
        config[key] = config['LanguageMapping'][language_int]

    def _def_osc_dispatch(self, address, *args):
        pass
        #print(f"{address}: {args}")

    def _process_osc(self):
        if config['ExtraLogging']:
            print("[OSCThread] Launching OSC server thread!")
        self.server.serve_forever()


'''
MAIN ROUTINE
'''
def main():
    global config
    # Load config
    cfgfile = os.path.join(os.path.dirname(os.path.realpath(__file__)), "Tools", "Config.yml")
    if os.path.exists(cfgfile):
        print("[VRCSubs] Loading config from", cfgfile)
        new_config = None
        with open(cfgfile, 'r', encoding="UTF-8") as f:
            new_config = load(f, Loader=Loader)
        if new_config is not None:
            for key in new_config:
                config[key] = new_config[key]

    # Start threads
    pst = threading.Thread(target=process_sound, daemon=True)
    pst.start()

    cat = threading.Thread(target=collect_audio, daemon=True)
    cat.start()
    
    osc = None
    launchOSC = False

    if config['ExtraLogging']:
        if config['FollowMicMute']:
            print("[VRCSubs] FollowMicMute is enabled in the config, speech recognition will pause when your mic is muted in-game!")
        else:
            print("[VRCSubs] FollowMicMute is NOT enabled in the config, speech recognition will work even while muted in-game!")

        if config['AllowOSCControl']:
            print("[VRCSubs] AllowOSCControl is enabled in the config, will listen for OSC controls!")


        if config['TranslateTo'] == config['CapturedLanguage'] and config['EnableTranslation']:
            print("[VRCSubs] TranslateTo is set to the same language as CapturedLanguage, translation is disabled!")
        elif config['EnableTranslation']:
            print(f"[VRCSubs] Translation is enabled. Recognized text will be translated from {conv_langcode(config['CapturedLanguage']).upper()} to {conv_langcode(config['TranslateTo']).upper()}.")

    if config['AllowOSCControl'] or config['FollowMicMute']:
        launchOSC = True

    if launchOSC:
        osc = OSCServer()
        osc.launch()

    pst.join()
    cat.join()
    
    if osc is not None:
        osc.shutdown()

if __name__ == "__main__":
    main()
from Core.voice_language import voice_for_text

ZIRA = (r'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_enUS_ZiraM',
        'Microsoft Zira')
HARUKA = (r'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_jaJP_HarukaM',
          'Microsoft Haruka')


def test_japanese_voice_picked_for_japanese_text():
    assert voice_for_text('こんにちは、皆さん', [ZIRA, HARUKA]) == HARUKA[0]


def test_no_voice_override_for_english_text():
    assert voice_for_text('hello world', [ZIRA, HARUKA]) is None


def test_no_override_when_no_japanese_voice_installed():
    assert voice_for_text('こんにちは', [ZIRA]) is None


def test_sapi_style_japanese_voice_id_matches():
    sapi = (r'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_JA-JP_HARUKA_11.0',
            'Microsoft Haruka Desktop - Japanese')
    assert voice_for_text('こんにちは', [ZIRA, sapi]) == sapi[0]


def test_korean_voice_picked_for_hangul_text():
    heami = (r'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_koKR_HeamiM',
             'Microsoft Heami')
    assert voice_for_text('안녕하세요', [ZIRA, HARUKA, heami]) == heami[0]


def test_chinese_voice_picked_for_han_text_without_kana():
    huihui = (r'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_zhCN_HuihuiM',
              'Microsoft Huihui')
    assert voice_for_text('你好世界', [ZIRA, HARUKA, huihui]) == huihui[0]


def test_speak_on_thread_uses_japanese_voice_for_japanese_text(frame):
    from unittest.mock import Mock
    frame.voices = [ZIRA, HARUKA]
    frame.speech = Mock()
    frame.speak_on_thread(500, 'こんにちは')
    assert frame.speech.speak.call_args.kwargs['voice'] == HARUKA[0]

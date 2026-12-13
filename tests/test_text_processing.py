from Core.text_processing import preprocess_text, word_window, highlight_indices


def test_preprocess_replaces_newlines_with_spaces():
    assert preprocess_text('a\nb\nc') == 'a b c'


def test_preprocess_replaces_urls_with_placeholder():
    out = preprocess_text('see http://example.com/page now')
    assert 'http' not in out
    assert '[URL]' in out


def test_preprocess_runs_newline_then_url_substitution():
    out = preprocess_text('line1\nhttp://e.com\nline2')
    assert '\n' not in out
    assert '[URL]' in out
    assert out.startswith('line1 ')
    assert out.endswith(' line2')


def test_preprocess_replaces_windows_drive_path_with_placeholder():
    out = preprocess_text('run C:\\GitLab\\SpeedReader\\SpeedReader.exe now')
    assert '[file path]' in out
    assert 'GitLab' not in out
    assert out.startswith('run') and out.endswith('now')


def test_preprocess_replaces_forward_slash_drive_path():
    out = preprocess_text('open C:/Users/me/file.txt')
    assert '[file path]' in out
    assert 'Users' not in out


def test_preprocess_replaces_unc_path():
    out = preprocess_text('share \\\\server\\share\\doc.txt here')
    assert '[file path]' in out
    assert 'server' not in out


def test_preprocess_keeps_colons_that_are_not_paths():
    text = 'Note: meet at 10:30 a:b Re:/r/python'
    assert preprocess_text(text) == text


def test_preprocess_replaces_email_with_placeholder():
    out = preprocess_text('mail me@example.com today')
    assert '[email]' in out
    assert 'example' not in out


def test_preprocess_replaces_guid_with_placeholder():
    out = preprocess_text('id 123e4567-e89b-12d3-a456-426614174000 ok')
    assert '[ID]' in out
    assert 'e89b' not in out


def test_preprocess_replaces_long_hex_hash():
    out = preprocess_text('commit 3e03be647ce7a1b2 done')
    assert '[hash]' in out
    assert '3e03' not in out


def test_preprocess_keeps_short_hex_like_words():
    text = 'the wall was defaced and he acceded'
    assert preprocess_text(text) == text


def test_preprocess_replaces_fenced_code_block():
    out = preprocess_text('see ```x = 1\ny = 2``` end')
    assert '[code]' in out
    assert 'x = 1' not in out
    assert out.endswith('end')


def test_preprocess_replaces_very_long_token():
    out = preprocess_text('key ' + 'Ab9_' * 15 + ' end')
    assert '[long text]' in out
    assert 'Ab9_' not in out


def test_preprocess_keeps_long_japanese_sentence():
    # Japanese has no spaces between words; a sentence is not a hash/path.
    sentence = 'こんにちは、素敵な皆さん、時間が経つのは早いですね。すぐにリトリートに再参加することを楽しみにしています。'
    assert len(sentence) >= 40
    assert preprocess_text(sentence) == sentence


def test_preprocess_keeps_plain_numbers():
    text = 'pay 1250000 by 20261010'
    assert preprocess_text(text) == text


def test_preprocess_handles_huge_token_quickly():
    import time
    start = time.perf_counter()
    out = preprocess_text('a' * 200000)
    assert time.perf_counter() - start < 1
    assert '[long text]' in out


def test_word_window_basic_slices():
    text = 'the quick brown fox'
    spoken, current, next_ = word_window(text, 4, 5)  # 'quick'
    assert spoken == 'the '
    assert current == 'quick'
    assert next_ == ' brown fox'


def test_word_window_clamps_left_at_zero():
    spoken, current, next_ = word_window('hello world', 0, 5)
    assert spoken == ''
    assert current == 'hello'


def test_word_window_respects_read_trail():
    spoken, current, next_ = word_window('abcdefghij', 5, 1, read_trail=2)
    assert spoken == 'de'
    assert current == 'f'
    assert next_ == 'gh'


def test_highlight_indices_single_line_format():
    assert highlight_indices(4, 5) == ('1.4', '1.9')


def test_fenced_code_left_for_code_placeholder():
    out = preprocess_text('# T\n```py\nx = **y**\n```')
    assert '[code]' in out
    assert '#' not in out and '```' not in out


def test_preprocess_strips_markdown_only_when_detected():
    reply = "- **Done**: tests pass\n- see `x` and [docs](https://d.io)"
    assert " ".join(preprocess_text(reply).split()) == "Done: tests pass see x and docs"
    plain = "Pay 5 * 3 * 2 now"
    assert preprocess_text(plain) == plain

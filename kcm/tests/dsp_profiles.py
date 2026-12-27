"""Reproducible test inputs for som31-init. No session or hardware access."""

STEREO = ('verde', 'rosa', 'duplo')
SAMPLE_RATE = 48000
PAGE_SIZE = 4096


def defaults():
    """A neutral v1 configuration with the original physical output order."""
    main = [125, 250, 500, 1000, 2000, 4000, 8000, 12000, 16000]
    sub = [25, 31.5, 40, 50, 63, 80, 100, 125]

    def channel(freqs, q):
        return dict(level=100, delay=0., mute=False, invert=False, bypass=False,
                    bands=[dict(freq=f, gain=0., q=q, kind=0, on=True) for f in freqs])

    def surround():
        channels = [dict(channel(main, 1.4), cut=120) for _ in range(3)]
        channels.append(dict(channel(sub, 2.5), cut=120))
        return dict(link=False, tie=True, channels=channels)

    def stereo():
        return dict(link=False, flip=[False, True],
                    channels=[channel([31.5, 63] + main, 1.4) for _ in range(2)])

    return dict(version=1, mode=0, swap=True, reverse=True, inverted=True,
                profiles=[surround(), surround()], stereo={k: stereo() for k in STEREO})


def cases():
    # Missing config, full custom profile, old config without stereo, invalid config.
    yield None
    for j in (1, 2):
        data = defaults()
        data.update(reverse=j == 1, swap=False, mode=j % 2, inverted=j == 2)
        for profile in [*data['profiles'], *data['stereo'].values()]:
            profile['tone_knobs'] = [
                dict(category=i % 3, outputs=[0, 1, 2, 3],
                     gain=2.7 if i % 2 == 0 else -6 if i != 3 else 2,
                     adaptive=bool(i % 2), auto=i < 4, freq=332, q=.7)
                for i in range(6)
            ]
            for i, channel in enumerate(profile['channels']):
                channel.update(level=92 - i * 7, delay=1.5 * i, invert=i == 1,
                               mute=i == 2, bypass=i == 2)
                for n, band in enumerate(channel['bands']):
                    band.update(kind=n % 3, gain=(n % 5) * 2.2 - 4., q=.7 + n / 10., on=n != 7)
        if j == 2:
            del data['stereo']
        yield data
    yield {'profiles': []}

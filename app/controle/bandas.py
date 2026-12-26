"""Knobs de EQ. A identidade da banda é a frequência, nunca a coluna do slider."""
from audio import STEREO, TONE_NAMES, physical_channels, tone_limit, tone_profile_key, tone_frequency


def hz_text(hz):
    return f'{hz:g} Hz'.replace('.', ',')
def tone_outputs(data,binding,route):
    available=set(physical_channels(data,route))
    return [i for i in binding['outputs'] if i in available]

def tone_max(data,binding,route):
    chosen=tone_outputs(data,binding,route)
    return max((tone_limit(binding['category'],i) for i in chosen),default=3.)

def tone_setting(binding,key):
    result={name:binding[name] for name in ('freq','q','adaptive','auto')}
    result['gain']=0.
    result.update(binding.get('profiles',{}).get(key,{}))
    return result

def tone_record(binding,key):
    return dict(category=binding['category'],outputs=list(binding['outputs']),**tone_setting(binding,key))

def gain_for_position(binding,data,route,db):
    return max(-12.,min(0.,db)) if db<=0 else min(tone_max(data,binding,route),db)


def db_text(db):
    return (f'{db:+.1f}' if db else '0,0').replace('.', ',') + ' dB'


def position_db(position):
    """O centro físico, incluindo os dois códigos MIDI centrais, é neutro."""
    pos = max(0., min(1., position))
    if abs(pos - .5) <= .5 / 127 + 1e-8:
        return 0.
    return round((pos - .5) * (24 if pos < .5 else 12), 1)


def catalog(data):
    result = {}
    for profile in data['profiles'] + [data['stereo'][key] for key in STEREO]:
        for i, channel in enumerate(profile['channels']):
            for band in channel['bands']:
                result.setdefault(band['freq'], set()).add(i)
    return result


def targets(profile, binding):
    """Resolve no perfil atual. Canais ausentes continuam no vínculo da mixagem."""
    chosen = set(binding['outputs'])
    if profile['link'] and chosen.intersection((0, 1)):
        chosen.update((0, 1))
    found = {}
    for i, channel in enumerate(profile['channels']):
        if i not in chosen:
            continue
        for band in channel['bands']:
            if band['freq'] == binding['hz']:
                found[i] = band
                break
    return found


def set_gain(profile, binding, db):
    gain = round(min(6., max(-12., db)), 1)
    changed = False
    for band in targets(profile, binding).values():
        if band['gain'] != gain:
            band['gain'] = gain
            changed = True
    return changed


def channel_state(profile, i, band):
    if i >= len(profile['channels']):
        return 'Canal fora deste perfil'
    if not band:
        return 'Sem essa banda neste perfil'
    if profile['channels'][i]['bypass']:
        return 'EQ desligado'
    if not band['on']:
        return 'Banda desativada'
    return db_text(band['gain'])

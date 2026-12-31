"""Known teacher views only. Never call this an exam or accept a cue as a cutoff."""
import io
from hashlib import sha256
from PIL import Image

# Source-specific, before the change being investigated. No later references here.
BEFORE = {
    232457: (1246, 'cbef5e9bfa2850bcffa2deaa49459a00bdeb6eb98f3920e0bef3ab29bae78fa4'),
    274026: (1509, '04d1ebde6aa54e820259ba820a127e6bd5ee000ddc7fff86ba560616d46e8270'),
    270735: (1491, '8c209d0dd58ce3ba80af60b617f6372dfa356d88aefd76b838d6de55b2142235'),
    290007: (1609, '78f6868737af44b8d194c3ce3c789129ad3bd38962eec9210147adae913af6d0'),
    290072: (1609, '9dcf59722667c5b790d133fddd83de1b1116f7c7ebebc3899f3d3a00f6a9cb56'),
    365094: (2046, 'cf470943220e5ce3f5780fae353ccac1f1c6747e4a8714f131360d17266d5174'),
    365845: (2050, 'bdd1217abd66eda989197982c428c3bb508729562968ebd17d1680fdfe7e8771'),
    365953: (2051, 'ca3d38a2d9ea94fd7466dc7611a32816a6f287f4234d7e12252c183f56e007c9'),
}

def one_view(cue, cutoff, requested, read_png):
    """A trusted reviewer must select the cutoff first. Fetch only that exact PNG."""
    if any(type(x) is not int for x in (cue,cutoff,requested)):
        raise ValueError('exact integers required')
    if requested!=cutoff or cutoff not in BEFORE or BEFORE[cutoff][0]!=cue:
        raise ValueError('not a reviewed boundary')
    data=read_png(requested)
    if type(data) is not bytes or sha256(data).hexdigest()!=BEFORE[cutoff][1]:
        raise ValueError('unverified image')
    with Image.open(io.BytesIO(data)) as im:
        if im.format!='PNG' or im.size!=(2560,1376) or im.n_frames!=1:
            raise ValueError('unexpected image')
        # No metadata, filenames, sheets, captions or teacher replies returned.
        return im.convert('RGB').tobytes()

def reviewer_view(cue, cutoff, read_png):
    """Trusted caller binds the boundary once, before handling a frame request."""
    if type(cue) is not int or type(cutoff) is not int or cutoff not in BEFORE or BEFORE[cutoff][0]!=cue:
        raise ValueError('unknown review case')
    def get(requested):
        return one_view(cue, cutoff, requested, read_png)
    return get

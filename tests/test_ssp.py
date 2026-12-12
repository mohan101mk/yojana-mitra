from ingest.ssp import parse_deadlines, parse_kannada_list, parse_scheme_list

HOME = """
<div class='ssp-acc-item'> <button class='ssp-acc-btn open' data-target='a' type='button'> <span>Social Welfare Department</span> <i></i> </button>
<div class='ssp-acc-body show' id='a'> <ul>
<li class='scheme-li' data-scheme-id='354' data-metric-type='2' style='cursor:pointer;'><i></i> SC Post Matric Scholarship(GoI)<i title='View eligibility'></i></li>
</ul> </div></div>
<div class='ssp-acc-item'> <button class='ssp-acc-btn' data-target='b' type='button'> <span>Backward Classes Welfare Department</span> </button>
<div class='ssp-acc-body' id='b'> <ul>
<li class='scheme-li' data-scheme-id='29' data-metric-type='2' style='cursor:pointer;'> Vidyasiri Food and Accommodation Scheme</li>
<li class='scheme-li' data-scheme-id='29' data-metric-type='2' style='cursor:pointer;'> duplicate</li>
</ul> </div></div>
<div class="pp-panel pp-show"
     id="ld-post">
  <h3 class='ld-card-main-title' id='x'>Social Welfare Department</h3>
  <p><strong>Last date ... is: 31/01/2027 </strong></p>
</div>
<div class="pp-panel"
     id="ld-pre"
     hidden="hidden">
  <h3 class='ld-card-main-title' id='y'>Social Welfare Department</h3>
  <p><strong>Last date ... is: 31/12/2026</strong></p>
</div>
"""


def test_parse_scheme_list_handles_open_class_and_dedupes():
    schemes = parse_scheme_list(HOME)
    assert [(s.scheme_id, s.department, s.level) for s in schemes] == [
        ("354", "Social Welfare Department", "post_matric"),
        ("29", "Backward Classes Welfare Department", "post_matric"),
    ]
    assert schemes[0].name == "SC Post Matric Scholarship(GoI)"


def test_parse_deadlines_per_level():
    assert parse_deadlines(HOME) == {
        ("post_matric", "Social Welfare Department"): "2027-01-31",
        ("pre_matric", "Social Welfare Department"): "2026-12-31",
    }


def test_parse_kannada_list():
    kn = HOME.replace("Social Welfare Department", "ಸಮಾಜ ಕಲ್ಯಾಣ ಇಲಾಖೆ")
    assert parse_kannada_list(kn)[("354", "2")][1] == "ಸಮಾಜ ಕಲ್ಯಾಣ ಇಲಾಖೆ"

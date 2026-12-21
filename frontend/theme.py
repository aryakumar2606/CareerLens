"""Static styling for the CareerLens workspace."""

STYLES = """
<style>
.block-container {max-width: 1240px; padding-top: 2.6rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] {border-right: 1px solid #dce6ed;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {letter-spacing: -.04em;}
.cl-hero {
    color: #fff; background: linear-gradient(120deg, #0d203c 5%, #173858 70%, #135752);
    border: 1px solid #274764; border-radius: 22px; padding: clamp(1.35rem, 4vw, 3rem);
    margin: 0 0 1.45rem; position: relative; isolation: isolate; overflow: hidden;
}
.cl-hero::before {
    content: ""; position: absolute; z-index: -1; width: 400px; height: 400px; right: -100px; top: -110px;
    border-radius: 50%; border: 1px solid #7ddbd14f;
    box-shadow: 0 0 0 32px #7ddbd112, 0 0 0 68px #7ddbd10e, 0 0 0 110px #7ddbd10a;
    pointer-events: none;
}
.cl-hero h1 {color: white; font-size: clamp(2rem, 5vw, 3.6rem); letter-spacing: -.055em;
    line-height: 1.04; padding: .25rem 0 .65rem; max-width: 750px;}
.cl-hero p {color: #dcebf1; font-size: 1.02rem; max-width: 570px; margin: 0;}
.cl-hero .cl-label {color: #8ce7da; letter-spacing: .13em; font-size: .75rem;
    font-weight: 700; text-transform: uppercase; margin-bottom: .5rem;}
.cl-steps {display: flex; flex-wrap: wrap; gap: .45rem 1rem; margin-top: 1.4rem; color: #d1f8f2;
    font-weight: 650; font-size: .82rem;}
.cl-step {padding: .35rem .65rem; border: 1px solid #a4e6db50; border-radius: 30px;}
.st-key-resume_intake, .st-key-profile_editor, [class*="st-key-match_card_"], [class*="st-key-employer_card_"] {
    background: #fff; border-radius: 15px;
}
[data-testid="stMetricValue"] {color: #08736d; font-weight: 690; letter-spacing: -.04em;}
@media (max-width: 640px) {
    .block-container {padding-inline: 1rem; padding-top: 2.5rem;}
    .cl-hero {border-radius: 15px;}
    .cl-hero::before {opacity: .35;}
}
</style>
"""

HERO = """
<section class="cl-hero" aria-label="CareerLens overview">
  <p class="cl-label">CareerLens</p>
  <h1>Find roles that fit your skills.</h1>
  <p>Turn your resume into a profile you can edit. Explore sample roles, compare postings you find, and see what to work on next.</p>
  <div class="cl-steps" aria-label="How it works">
    <span class="cl-step">Upload your resume</span>
    <span class="cl-step">Review your profile</span>
    <span class="cl-step">Explore your matches</span>
  </div>
</section>
"""

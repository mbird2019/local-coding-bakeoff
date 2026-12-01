from lib.svgcheck import check_svg

def check(answer, ctx=None):
    return check_svg(answer, ctx, min_text=0)

class ThemeConfig:
    COLOR_BG_DARK = "#0d0f16"          
    COLOR_BG_LIGHT = "#e2e8f0"         
    COLOR_CARD_DARK = "#161922"        
    COLOR_CARD_LIGHT = "#ffffff"       
    COLOR_BORDER_DARK = "#1f2937"      
    COLOR_BORDER_LIGHT = "#cbd5e1"     
    COLOR_CARD_DRAG_HOVER_DARK = "#202534"
    COLOR_CARD_DRAG_HOVER_LIGHT = "#f1f5f9"
    COLOR_TEXT_TITLE_DARK = "#ffffff"
    COLOR_TEXT_TITLE_LIGHT = "#0f172a" 
    COLOR_TEXT_BODY_DARK = "#e2e8f0"
    COLOR_TEXT_BODY_LIGHT = "#1e293b"  

    COLOR_ACCENT = "#2563eb"           
    COLOR_SUCCESS = "#10b981"          
    COLOR_DANGER = "#f43f5e"           
    COLOR_INACTIVE = "#64748b"         

    COLOR_WAVE_DARK_FILL = "#00f0ff"       
    COLOR_WAVE_DARK_FILL_ALT = "#38bdf8"   
    COLOR_WAVE_DARK_LINE = "#0284c7"       
    COLOR_WAVE_LIGHT_FILL = "#4338ca"      
    COLOR_WAVE_LIGHT_FILL_ALT = "#6366f1"  
    COLOR_WAVE_LIGHT_LINE = "#312e81"      

    # Flat-layout tokens. The v6.2 beta UI avoids stacked rounded cards: the
    # window is one flat surface divided by hairline rules, and only real input
    # controls (entries, lists, log) get a filled background.
    COLOR_SURFACE = ("#f1f5f9", "#12151d")
    COLOR_INPUT_LIGHT = "#f8fafc"
    COLOR_INPUT_DARK = "#0b0d12"
    COLOR_INPUT = (COLOR_INPUT_LIGHT, COLOR_INPUT_DARK)
    COLOR_LINE = ("#d5dde8", "#2b3342")
    COLOR_HOVER = ("#e8edf5", "#1b202a")
    COLOR_NAV_ACTIVE = ("#e8edf5", "#1b202a")

    # CustomTkinter accepts (light, dark) tuples and switches them automatically
    # when set_appearance_mode() changes. Keeping the pairs here means the
    # theme toggle does not have to rebuild every widget.
    COLOR_CARD = (COLOR_CARD_LIGHT, COLOR_CARD_DARK)
    COLOR_BG = (COLOR_BG_LIGHT, COLOR_BG_DARK)
    COLOR_TEXT_TITLE = (COLOR_TEXT_TITLE_LIGHT, COLOR_TEXT_TITLE_DARK)
    COLOR_TEXT_BODY = (COLOR_TEXT_BODY_LIGHT, COLOR_TEXT_BODY_DARK)
    COLOR_BORDER = (COLOR_BORDER_LIGHT, COLOR_BORDER_DARK)

    FONT_BRAND = ("Microsoft JhengHei", 17, "bold")
    FONT_TITLE = ("Microsoft JhengHei", 20, "bold")
    FONT_TITLE_LARGE = ("Microsoft JhengHei", 15, "bold")
    FONT_STATUS = ("Microsoft JhengHei", 12, "bold")
    FONT_TITLE_CARD = ("Microsoft JhengHei", 13, "bold")
    FONT_SECTION = ("Microsoft JhengHei", 14, "bold")
    FONT_NAV = ("Microsoft JhengHei", 12)
    FONT_NAV_ACTIVE = ("Microsoft JhengHei", 12, "bold")
    FONT_LABEL = ("Microsoft JhengHei", 10, "bold")
    FONT_BODY = ("Microsoft JhengHei", 11)
    FONT_SMALL = ("Microsoft JhengHei", 10)
    FONT_CODE = ("Consolas", 10)
    FONT_MONO_SMALL = ("Consolas", 9)
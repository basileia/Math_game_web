"""
Herní objekty vykreslované přes pygame.

Souřadnice zůstávají stejné jako v původní pyglet verzi: bod [0, 0] je
vlevo DOLE a y roste nahoru. Pygame má [0, 0] vlevo NAHOŘE, proto se
y při kreslení převádí funkcí flip_y().
"""
import pygame

# pyglet bere velikost písma v bodech, pygame v pixelech a jeho výchozí
# písmo je menší, proto velikost násobíme
FONT_SCALE = 1.7
_fonts = {}
_y_offset = 0


def get_font(size):
    """Vrátí písmo dané velikosti (načte ho jen jednou)"""
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, int(size * FONT_SCALE))
    return _fonts[size]


def get_fitting_font(size, text, max_width):
    size = max(1, int(size))
    while size > 1:
        font = get_font(size)
        if font.size(text)[0] <= max_width:
            return font
        size -= 1
    return get_font(size)


def set_y_offset(offset):
    global _y_offset
    _y_offset = max(0, int(offset))


def flip_y(y):
    """Převede y ze souřadnic pygletu (odspodu) na souřadnice pygame (odshora)"""
    return pygame.display.get_surface().get_height() - _y_offset - y


class Text_to_print:
    def __init__(self, font_size, coord, speed, text, color, max_width=None):
        self.font_size = font_size
        self.coord = coord
        self.speed = speed
        self.text = text
        self.color = color
        self.max_width = max_width
        self._fit_key = None
        self._fit_font = None

    def draw_text(self, position_x, extra=""):
        """Text rendering function"""
        screen = pygame.display.get_surface()
        text = self.text + extra
        if self.max_width is None:
            font = get_font(self.font_size)
        else:
            fit_key = self.font_size, text, self.max_width
            if fit_key != self._fit_key:
                self._fit_font = get_fitting_font(
                    self.font_size, text, self.max_width)
                self._fit_key = fit_key
            font = self._fit_font
        image = font.render(text, True, self.color[:3])
        rect = image.get_rect()
        # stejně jako v pygletu: y je účaří (baseline) textu
        rect.top = flip_y(self.coord[1]) - font.get_ascent()
        if position_x == "center":
            rect.centerx = self.coord[0]
        elif position_x == "right":
            rect.right = self.coord[0]
        else:
            rect.left = self.coord[0]
        screen.blit(image, rect)


class Line:
    def __init__(self, coordx, coordy, color, thickness):
        self.coordx = coordx
        self.coordy = coordy
        self.color = color
        self.thickness = thickness

    def _draw_points(self, count, closed=False):
        screen = pygame.display.get_surface()
        points = [(self.coordx[i], flip_y(self.coordy[i])) for i in range(count)]
        pygame.draw.lines(screen, self.color[:3], closed, points,
                          max(1, round(self.thickness)))

    def draw_line(self):
        """Function for drawing a line"""
        self._draw_points(2)


class Rectangle(Line):
    def draw_rectangle(self):
        """Function for drawing a rectangle"""
        self._draw_points(4, closed=True)


class Bucket(Rectangle):
    def draw_bucket(self):
        """Function for drawing a line angled at two points"""
        self._draw_points(4)

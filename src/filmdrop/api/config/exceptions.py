from filmdrop.exceptions import FilmDropError


class ConfigError(FilmDropError):
    pass


class ConfigParsingError(ConfigError):
    pass

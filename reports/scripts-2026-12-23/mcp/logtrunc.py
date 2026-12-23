# configure_logging() puis un message de 10 000 caractères : longueur de la ligne émise sur stderr
import logging
from mcp.server.mcpserver.utilities.logging import configure_logging
configure_logging("INFO")
logging.getLogger("t").warning("X" * 10000 + "FIN")

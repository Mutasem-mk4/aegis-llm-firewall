from typing import AsyncGenerator
from app.engine.anonymizer.vault import RequestVault

class StreamBufferMonitor:
    """
    Advanced sliding-window buffer for Streaming Responses.
    If an LLM returns a placeholder token in chunks like `[EM`, `AIL`, `_1]`,
    this monitor holds the stream, forms the token, replaces it using the Vault,
    and then releases it into the output stream safely!
    """
    def __init__(self, vault: RequestVault):
        self.vault = vault
        self.buffer = ""
        self.in_bracket = False
        
    async def process_stream(self, stream: AsyncGenerator[str, None]) -> AsyncGenerator[str, None]:
        async for chunk in stream:
            for char in chunk:
                if char == '[':
                    if self.in_bracket:
                        # We were already holding a bracket, but got another one.
                        # Yield the previous buffer immediately and start fresh.
                        yield self.buffer
                    self.in_bracket = True
                    self.buffer = "["
                elif char == ']':
                    if self.in_bracket:
                        self.buffer += "]"
                        # Reached the end of a bracketed term!
                        # Check if it was a real Vault Token or just normal brackets.
                        deanonymized = self.vault.deanonymize(self.buffer)
                        yield deanonymized
                        
                        # Reset for next checks
                        self.buffer = ""
                        self.in_bracket = False
                    else:
                        yield "]"
                else:
                    if self.in_bracket:
                        self.buffer += char
                        
                        # Failsafe: If the buffer gets suspiciously large (e.g. 100 chars), 
                        # it's definitely not a PII token. Release it to avoid infinite lag.
                        if len(self.buffer) > 100:
                            yield self.buffer
                            self.buffer = ""
                            self.in_bracket = False
                    else:
                        yield char
                        
        # Stream has fully ended, if we are still holding something, release it
        if self.buffer:
            yield self.buffer

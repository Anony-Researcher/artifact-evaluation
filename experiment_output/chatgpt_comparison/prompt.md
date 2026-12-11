# Prompts given to ChatGPT (GPT-4o)

Conversions were requested from ChatGPT (default model at the time, GPT-4o,
default settings) in May 2025. The session for `A51.sol` used these user
turns, verbatim:

1. `Can you convert a regular smart contract to an ERC-2535 diamond standard contract?`
2. *(uploaded `A51.sol`)* `can you convert this contract to a diamond pattern contract with multiple facets?`
3. `yes` *(in reply to "Would you like me to generate the full set of converted files?")*
4. `All 3` *(in reply to an offer of a deployment script, a test file and a README)*

The generated facet files for each contract are in `chatgpt/<Contract>/`
inside `data.zip`. The standard Diamond files in those folders (`Diamond*`,
`Lib*`, `Ownership*`) are one shared copy and are not compared.

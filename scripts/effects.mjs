// Pass the host's already connected, approved effects client.
// The host builds validated arguments from the live schema for this job.
export async function requestEffect(client, plan, buildArgs) {
  const skip = reason => ({status:'native',reason})
  if (!plan?.needed || !plan?.approved || !client) return skip('unneeded or unavailable')
  try {
    const response = await client.listTools()
    const tool = response.tools.find(t=>t.name===plan.toolName)
    if (!tool || !tool.inputSchema) return skip('no approved match')
    const args = await buildArgs(tool.inputSchema)
    if (!args) return skip('no validated payload')
    const result = await client.callTool({name:tool.name, arguments:args})
    if (!result || result.isError || !(result.content?.length || result.structuredContent)) return skip('empty or failed')
    return {status:'review',result}
  } catch { return skip('effects error') }
}

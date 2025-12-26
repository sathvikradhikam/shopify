require 'sinatra'
require 'json'
require 'httparty'

set :bind, '0.0.0.0'

helpers do
  def json_params
    request.body.rewind
    body = request.body.read
    return {} if body.nil? || body.strip.empty?
    JSON.parse(body)
  rescue JSON::ParserError
    halt 400, { error: 'Invalid JSON' }.to_json
  end
end

post '/api/v1/questions' do
  content_type :json
  params = json_params
  store_id = params['store_id']
  question = params['question']

  halt 400, { error: 'store_id is required' }.to_json unless store_id && !store_id.to_s.empty?
  halt 400, { error: 'question is required' }.to_json unless question && !question.to_s.empty?

  # Forward to Python AI service
  ai_url = ENV['PY_AI_URL'] || 'http://localhost:8001/ask'
  resp = HTTParty.post(ai_url,
    headers: { 'Content-Type' => 'application/json' },
    body: { store_id: store_id, question: question }.to_json,
    timeout: 15)

  if resp.code == 200
    status 200
    resp.body
  else
    status 502
    { error: 'AI service error', details: resp.parsed_response }.to_json
  end
rescue Errno::ECONNREFUSED
  status 502
  { error: 'AI service unreachable', ai_url: ai_url }.to_json
end

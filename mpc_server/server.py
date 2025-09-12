from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import random
from datetime import datetime
import requests, json

app = Flask(__name__, template_folder="templates")
CORS(app)

# ============ TOOL: CALCULATOR ============
def calculator(operation, a, b):
    """
    Simple calculator with basic operations.
    Note: sqrt ignores 'b'; pow uses a ** b.
    """
    import math
    operations = {
        'add': lambda x, y: x + y,
        'subtract': lambda x, y: x - y,
        'multiply': lambda x, y: x * y,
        'divide': lambda x, y: x / y if y != 0 else "Error: Division by zero",
        'sqrt': lambda x, _: math.sqrt(x),
        'pow': lambda x, y: x ** y
    }
    if operation in operations:
        return operations[operation](a, b)
    return f"Operation '{operation}' is not supported"

# ============ TOOL: WEATHER (SIMULATED) ============
def weather_tool(city):
    """
    Simulated weather tool (for production, call a real API).
    """
    cities_data = {
        'madrid': {'temp': 22, 'condition': 'Sunny', 'humidity': 45},
        'barcelona': {'temp': 24, 'condition': 'Partly cloudy', 'humidity': 65},
        'mexico': {'temp': 28, 'condition': 'Rainy', 'humidity': 80},
        'new york': {'temp': 18, 'condition': 'Cloudy', 'humidity': 70},
        'tokyo': {'temp': 20, 'condition': 'Clear', 'humidity': 55}
    }
    key = city.lower()
    data = cities_data.get(key, {
        'temp': random.randint(15, 35),
        'condition': random.choice(['Sunny', 'Cloudy', 'Rainy', 'Clear']),
        'humidity': random.randint(40, 90)
    })
    return {
        'city': city,
        'temperature': f"{data['temp']}°C",
        'condition': data['condition'],
        'humidity': f"{data['humidity']}%",
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

# ============ TOOL: TEXT PROCESSOR ============
def text_processor(text, operation):
    ops = {
        'uppercase': lambda t: t.upper(),
        'lowercase': lambda t: t.lower(),
        'reverse':   lambda t: t[::-1],
        'count_words': lambda t: f"{len(t.split())} words",
        'count_chars': lambda t: f"{len(t)} characters"
    }
    if operation in ops:
        return {'original': text, 'result': ops[operation](text), 'operation': operation}
    return f"Operation '{operation}' is not supported"

# ============ MCP ENDPOINT: LIST TOOLS ============
@app.route('/tools', methods=['GET'])
def list_tools():
    return jsonify({
        "tools": [
            {"name": "calculator", "description": "Performs basic math operations",
                "parameters": {"operation": "add|subtract|multiply|divide|sqrt|pow", "a": "number", "b": "number"}},
            {"name": "weather", "description": "Gets weather information for a city (simulated)",
                "parameters": {"city": "city name"}},
            {"name": "text_processor", "description": "Processes text with various operations",
                "parameters": {"text": "text to process", "operation": "uppercase|lowercase|reverse|count_words|count_chars"}}
        ]
    })

# ============ SIMPLE RULE-BASED DECIDER ============
def decide_and_execute(message):
    """
    Keyword-based router for simple, low-latency decisions.
    """
    msg = message.lower()
    math_kw = ['sum', 'add', 'plus', '+', 'subtract', 'minus', '-', 'multiply', 'times', 'x', '*', 'divide', '/', '÷', '÷', 'divided', 'by']
    # Include Spanish keywords as well (optional)
    math_kw += ['suma','sumar','más','resta','restar','menos','multiplica','multiplicar','por','divide','dividir','entre','×']

    weather_kw = ['weather', 'climate', 'temperature', 'rain', 'sunny', 'cloudy', 'forecast', 'tiempo', 'clima', 'temperatura', 'llueve', 'sol']
    text_kw = ['uppercase', 'lowercase', 'reverse', 'count', 'words', 'characters', 'mayúscula', 'minúscula', 'reversa', 'voltear', 'palabras']

    import re
    # Calculator
    if any(k in msg for k in math_kw):
        nums = re.findall(r'-?\d+\.?\d*', msg)
        if len(nums) >= 2:
            a, b = float(nums[0]), float(nums[1])
            if any(k in msg for k in ['sum', 'add', 'plus', '+', 'suma', 'sumar', 'más']): op = 'add'
            elif any(k in msg for k in ['subtract', 'minus', '-', 'resta', 'restar', 'menos']): op = 'subtract'
            elif any(k in msg for k in ['multiply', 'times', 'x', '*', 'multiplica', 'multiplicar', 'por', '×']): op = 'multiply'
            elif any(k in msg for k in ['divide', '/', '÷', 'divided', 'entre', 'dividir']): op = 'divide'
            else: op = 'add'
            res = calculator(op, a, b)
            return {'tool_used':'calculator','parameters':{'operation':op,'a':a,'b':b},'result':res,
                    'response':f"I used the calculator: {a} {op} {b} = {res}"}

    # Weather
    if any(k in msg for k in weather_kw):
        cities = ['madrid','barcelona','mexico','new york','tokyo','paris','london','berlin','rome']
        city = 'Madrid'
        for c in cities:
            if c in msg: 
                city = c.title()
                break
        res = weather_tool(city)
        return {'tool_used':'weather','parameters':{'city':city},'result':res,
                'response':f"Weather in {city}: {res['temperature']}, {res['condition']}, Humidity: {res['humidity']}"}

    # Text
    if any(k in msg for k in text_kw):
        quoted = re.findall(r'"([^"]*)"', message)
        text = quoted[0] if quoted else message
        if 'uppercase' in msg or 'mayúscula' in msg: op='uppercase'
        elif 'lowercase' in msg or 'minúscula' in msg: op='lowercase'
        elif 'reverse' in msg or 'reversa' in msg or 'voltear' in msg: op='reverse'
        elif 'count' in msg and ('word' in msg or 'palabra' in msg): op='count_words'
        else: op='count_chars'
        res = text_processor(text, op)
        return {'tool_used':'text_processor','parameters':{'text':text,'operation':op},'result':res,
                'response':f"Processed text: {res['result']}"}

    # Fallback
    return {'tool_used':None,'result':None,
            'response':"I couldn’t detect a tool. I can help with: math, weather, or text processing."}

# ============ LLM-BASED DECISION (OLLAMA) ============
def decide_with_ollama(message):
    system_prompt = """You are an assistant that decides which tool to use.

TOOLS: 
- calculator (math: add, subtract, multiply, divide)
- weather (city weather info)
- text_processor (uppercase, lowercase, reverse, count)

INSTRUCTIONS:
- Reply ONLY with the tool name
- If no tool is needed, reply "none"

Examples:
- "5+3" -> calculator
- "Weather Madrid" -> weather
- "Make it uppercase" -> text_processor

User: """ + message + "\nTool:"
    try:
        r = requests.post('http://127.0.0.1:11434/api/generate',
                          json={'model':'tinyllama','prompt':system_prompt,'stream':False,
                                'options':{'temperature':0.3,'num_predict':20}}, timeout=15)
        if r.status_code == 200:
            resp = r.json()['response'].strip().lower()
            if 'calculator' in resp: return 'calculator'
            if 'weather' in resp: return 'weather'
            if 'text_processor' in resp or 'text' in resp: return 'text_processor'
    except Exception as e:
        print("Ollama error:", e)
    return None

def generate_llm_response(message):
    try:
        r = requests.post('http://127.0.0.1:11434/api/generate',
                          json={'model':'tinyllama',
                                'prompt':f"You are a friendly and concise assistant.\nUser: {message}\nAssistant:",
                                'stream':False,'options':{'temperature':0.7,'num_predict':100}}, timeout=20)
        if r.status_code == 200:
            txt = r.json()['response']
            return {'tool_used':'direct_llm','result':txt,'response':f"🤖 {txt}"}
    except Exception:
        pass
    return {'tool_used':None,'result':None,'response':"❌ LLM error or not available"}

def execute_with_llm_decision(message):
    """
    Ask an LLM which tool to use, then extract parameters and execute.
    """
    import re
    tool = decide_with_ollama(message)
    if tool == 'calculator':
        nums = re.findall(r'-?\d+\.?\d*', message)
        if len(nums) >= 2:
            a, b = float(nums[0]), float(nums[1])
            ml = message.lower()
            if any(k in ml for k in ['sum','add','plus','+','suma','sumar','más','plus']): op='add'
            elif any(k in ml for k in ['subtract','minus','-','resta','restar','menos']): op='subtract'
            elif any(k in ml for k in ['multiply','times','x','*','multiplica','multiplicar','por','×']): op='multiply'
            elif any(k in ml for k in ['divide','/','÷','divided','entre','dividir']): op='divide'
            else: op='add'
            res = calculator(op, a, b)
            return {'tool_used':'calculator (LLM)','parameters':{'operation':op,'a':a,'b':b},
                    'result':res,'response':f"🤖 Calculator: {a} {op} {b} = {res}"}
    elif tool == 'weather':
        cities = ['madrid','barcelona','mexico','new york','tokyo','paris','london','berlin','rome']
        ml = message.lower()
        city = 'Madrid'
        for c in cities:
            if c in ml:
                city = c.title()
                break
        res = weather_tool(city)
        return {'tool_used':'weather (LLM)','parameters':{'city':city},'result':res,
                'response':f"🤖 Weather in {city}: {res['temperature']}, {res['condition']}"}
    elif tool == 'text_processor':
        quoted = re.findall(r'"([^"]*)"', message)
        text = quoted[0] if quoted else message
        ml = message.lower()
        if 'uppercase' in ml or 'mayúscula' in ml: op='uppercase'
        elif 'lowercase' in ml or 'minúscula' in ml: op='lowercase'
        elif 'reverse' in ml or 'reversa' in ml: op='reverse'
        else: op='count_words'
        res = text_processor(text, op)
        return {'tool_used':'text_processor (LLM)','parameters':{'text':text,'operation':op},
                'result':res,'response':f"🤖 Processed text: {res['result']}"}
    else:
        # No tool needed or decision failed → direct LLM reply
        return generate_llm_response(message)

# ============ AGGREGATION TOOLS (for composition) ============
def multi_weather_tool(cities):
    if isinstance(cities, str):
        cities = [cities]
    results = {}
    for city in cities[:5]:
        try:
            results[city] = weather_tool(city)
        except Exception:
            results[city] = {"error": f"Could not get weather for {city}"}
    return {"cities_count": len(results),
            "weather_data": results,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

def batch_calculator_tool(operations):
    out = []
    for op in operations[:10]:
        try:
            r = calculator(op.get('operation', 'add'), op.get('a', 0), op.get('b', 0))
            out.append({"operation": f"{op.get('a')} {op.get('operation')} {op.get('b')}", "result": r})
        except Exception as e:
            out.append({"operation": f"{op.get('a')} {op.get('operation')} {op.get('b')}", "error": str(e)})
    return {"calculations": out, "total_operations": len(out)}

# ============ WORKFLOWS WITH LLM PLANNING ============
def plan_workflow_with_llm(message):
    planning_prompt = f"""You are a task planner.

TOOLS:
- calculator, weather, multi_weather, text_processor, batch_calculator

Respond in JSON ONLY:
{{"workflow":[{{"step":1,"action":"tool","params":{{}},"description":"..."}}], "needs_analysis": true/false}}

User: {message}
Plan:"""
    try:
        r = requests.post('http://127.0.0.1:11434/api/generate',
                          json={'model':'tinyllama','prompt':planning_prompt,'stream':False,
                                'options':{'temperature':0.3,'num_predict':200}}, timeout=20)
        if r.status_code == 200:
            resp = r.json()['response']
            s, e = resp.find('{'), resp.rfind('}') + 1
            if s != -1 and e > 0:
                return json.loads(resp[s:e])
    except Exception as e:
        print("Planner error:", e)
    return analyze_message_for_workflow(message)

def analyze_message_for_workflow(message):
    """
    Fallback: heuristic planning when LLM planner fails.
    """
    ml = message.lower()
    # Comparative weather
    if 'weather' in ml or 'clima' in ml or 'tiempo' in ml:
        if any(w in ml for w in ['compare','versus','vs','better','worse','compara','mejor','peor']):
            cities=[]; common=['madrid','barcelona','sevilla','valencia','paris','london','berlin','rome','tokyo']
            for c in common:
                if c in ml: cities.append(c.title())
            if len(cities) >= 2:
                return {"workflow":[
                    {"step":1,"action":"multi_weather","params":{"cities":cities},"description":f"Weather for {len(cities)} cities"},
                    {"step":2,"action":"analyze","params":{},"description":"Compare and recommend"}
                ],"needs_analysis":True}
    # Multiple calculations
    import re
    nums = re.findall(r'\d+', ml)
    if len(nums) >= 4 and any(op in ml for op in ['sum','add','subtract','calculate','operations','suma','resta','calcula','operaciones']):
        return {"workflow":[
            {"step":1,"action":"batch_calculator","params":{"operations":"from_message"},"description":"Multiple calculations"},
            {"step":2,"action":"analyze","params":{},"description":"Summary"}
        ],"needs_analysis":True}
    # Simple fallback → delegate to LLM decision
    return {"workflow":[{"step":1,"action":"simple","params":{},"description":"Simple task"}],"needs_analysis":False}

def extract_operations_from_message(message):
    """
    Extract operations like '15+25, 30*2, 100/4'
    """
    import re
    pats = re.findall(r'(\d+)\s*([+\-*/])\s*(\d+)', message)
    ops=[]
    for a,op,b in pats:
        m={'+':'add','-':'subtract','*':'multiply','/':'divide'}
        ops.append({'a':int(a),'b':int(b),'operation':m.get(op,'add')})
    if not ops:
        nums = re.findall(r'\d+', message)
        for i in range(0, len(nums)-1, 2):
            ops.append({'a':int(nums[i]),'b':int(nums[i+1]),'operation':'add'})
    return ops[:5]

def synthesize_results(original_message, workflow_results):
    """
    Ask the LLM to synthesize multi-step results into a single useful answer.
    """
    context = f"User asked: '{original_message}'\n\nResults:\n"
    for r in workflow_results:
        context += f"\n{r.get('action','').upper()}:\n{str(r.get('result',{}))[:500]}\n"
    prompt = context + "\nINSTRUCTIONS: Summarize and recommend. Clear, helpful answer (not JSON)."
    try:
        rr = requests.post('http://127.0.0.1:11434/api/generate',
                           json={'model':'tinyllama','prompt':prompt,'stream':False,
                                 'options':{'temperature':0.7,'num_predict':250}}, timeout=25)
        if rr.status_code == 200:
            analysis = rr.json()['response']
            return {'tool_used':'workflow_composition','workflow_steps':len(workflow_results),
                    'result':workflow_results,'response':f"🔗 {analysis}"}
    except Exception as e:
        print("Synthesis error:", e)
    return {'tool_used':'workflow_basic','workflow_steps':len(workflow_results),
            'result':workflow_results,'response':f"Executed {len(workflow_results)} steps. Results available."}

def execute_workflow(message, plan):
    results=[]
    for step in plan.get("workflow", []):
        act = step.get("action"); params = step.get("params",{})
        if act == "multi_weather":
            results.append({"action":act,"result":multi_weather_tool(params.get("cities",[]))})
        elif act == "batch_calculator":
            ops = extract_operations_from_message(message) if params.get("operations")=="from_message" else []
            results.append({"action":act,"result":batch_calculator_tool(ops)})
        elif act == "weather":
            results.append({"action":act,"result":weather_tool(params.get("city","Madrid"))})
        elif act == "calculator":
            results.append({"action":act,"result":calculator(params.get("operation","add"), params.get("a",0), params.get("b",0))})
        elif act == "simple":
            return execute_with_llm_decision(message)
        elif act == "analyze":
            continue
    if plan.get("needs_analysis", False):
        return synthesize_results(message, results)
    return results[-1] if results else {"response":"No actions were executed"}

# ============ HTTP ENDPOINTS: COMPOSITION / HEALTH / CHAT ============
@app.route('/chat-compose', methods=['POST'])
def chat_compose():
    data = request.json or {}
    msg = data.get('message','').strip()
    if not msg:
        return jsonify({"error":"No message provided"}), 400
    plan = plan_workflow_with_llm(msg)
    result = execute_workflow(msg, plan)
    return jsonify(result)

@app.route('/health-compose', methods=['GET'])
def health_compose():
    return jsonify({"composition_features":[
        "multi_weather","batch_calculator","workflow_planning","llm_synthesis"],"status":"available"})

@app.route('/chat-llm', methods=['POST'])
def chat_with_llm():
    data = request.json or {}
    msg = data.get('message','').strip()
    if not msg:
        return jsonify({"error":"No message provided"}), 400
    result = execute_with_llm_decision(msg)
    return jsonify(result)

@app.route('/health-ollama', methods=['GET'])
def health_ollama():
    try:
        r = requests.get('http://127.0.0.1:11434/api/tags', timeout=5)
        if r.status_code == 200:
            models = r.json().get('models', [])
            return jsonify({"ollama_status":"available","models":[m['name'] for m in models]})
    except:
        pass
    return jsonify({"ollama_status":"unavailable"}), 503

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json or {}
    msg = data.get('message','').strip()
    if not msg:
        return jsonify({"error":"No message provided"}), 400
    result = decide_and_execute(msg)
    return jsonify(result)

@app.route('/execute', methods=['POST'])
def execute_tool():
    data = request.json or {}
    tool = data.get('tool')
    p = data.get('parameters', {})
    try:
        if tool == 'calculator':
            r = calculator(p.get('operation'), p.get('a', 0), p.get('b', 0))
        elif tool == 'weather':
            r = weather_tool(p.get('city', 'Madrid'))
        elif tool == 'text_processor':
            r = text_processor(p.get('text', ''), p.get('operation', 'uppercase'))
        else:
            return jsonify({"error": f"Tool '{tool}' not found"}), 404
        return jsonify({"result": r, "tool": tool})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/')
def home():
    # Make sure templates/index.html exists
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True, port=5001)
"""Original, executable problem fixtures. Expected answers never leave the API."""
import math
import json
from pathlib import Path

# Each test supplies positional arguments and an expected JSON-compatible result.
PROBLEMS=[]
def add(slug,title,topic,difficulty,signature,description,examples,hidden,solution,hint):
    PROBLEMS.append(dict(id=slug,title=title,topic=topic,difficulty=difficulty,
        signature=signature,description=description,starter=f'def solve({signature}):\n    # Write your solution here\n    pass\n',
        examples=[{'args':a,'expected':b} for a,b in examples],hidden=[{'args':a,'expected':b} for a,b in hidden],
        solution=solution.strip()+'\n',hint=hint))

add('two-sum','Two Sum','Python & DSA','Easy','nums, target','Given a list of integers nums and an integer target, return the zero-based indices of two distinct elements whose sum equals target. If several pairs exist, scan from left to right and return the first matching pair, using the earliest prior index. Return an empty list if no matching pair exists.',[([[2,7,11,15],9],[0,1])],[([[3,3],6],[0,1]),([[1,4,2,5],6],[1,2]),([[],0],[])],'''def solve(nums,target):
    seen={}
    for i,x in enumerate(nums):
        if target-x in seen: return [seen[target-x],i]
        seen.setdefault(x,i)
    return []''','Store previously seen values in a hash map.')
PROBLEMS[-1]['examples'][0]['explanation'] = 'nums[0] + nums[1] = 2 + 7 = 9, so return [0, 1].'
add('moving-average','Moving Average','Python & DSA','Easy','nums, k','Return averages of each contiguous window of size k. Return [] if k is invalid.',[([[1,2,3,4],2],[1.5,2.5,3.5])],[([[5],1],[5]),([[2,4],3],[]),([[-2,2,6],2],[0,4])],'''def solve(nums,k):
    if k<=0 or k>len(nums): return []
    s=sum(nums[:k]); out=[s/k]
    for i in range(k,len(nums)):
        s+=nums[i]-nums[i-k]; out.append(s/k)
    return out''','Maintain a rolling sum.')
add('top-frequency','Top Frequencies','Python & DSA','Easy','nums, k','Return up to k distinct values ordered by descending frequency, breaking ties by ascending value. k >= 0.',[([[1,1,2,3,3,3],2],[3,1])],[([[4,2,4,2],3],[2,4]),([[],3],[]),([[1],0],[])],'''from collections import Counter
def solve(nums,k):
    counts=Counter(nums)
    return sorted(counts,key=lambda x:(-counts[x],x))[:k]''','Sort frequency counts with a deterministic tie-breaker.')
add('matrix-transpose','Matrix Transpose','Math & NumPy','Easy','matrix','Transpose a rectangular matrix. Empty matrix returns [].',[([[[1,2,3],[4,5,6]]],[[1,4],[2,5],[3,6]])],[([[[1]]],[[1]]),([[]],[]),([[[1],[2]]],[[1,2]])],'''def solve(matrix):
    return [list(col) for col in zip(*matrix)]''','Columns become rows.')
add('dot-product','Dot Product','Math & NumPy','Easy','a, b','Compute the dot product of two equal-length vectors.',[([[1,2],[3,4]],11)],[([[],[]],0),([[-2,4],[3,1]],-2),([[0],[9]],0)],'''def solve(a,b):
    return sum(x*y for x,y in zip(a,b))''','Multiply corresponding elements and sum.')
add('cosine','Cosine Similarity','Math & NumPy','Easy','a, b','Compute cosine similarity. Return 0 if either vector has zero norm.',[([[1,0],[1,1]],2**-.5)],[([[1,2],[1,2]],1),([[1,0],[-1,0]],-1),([[0,0],[1,2]],0)],'''import math
def solve(a,b):
    n=math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
    return sum(x*y for x,y in zip(a,b))/n if n else 0''','Divide the dot product by the product of L2 norms.')
add('variance','Population Variance','Math & NumPy','Easy','values','Calculate population variance (divide by n). Empty input returns 0.',[([[1,2,3]],2/3)],[([[5,5]],0),([[]],0),([[-2,2]],4)],'''def solve(values):
    if not values: return 0
    m=sum(values)/len(values)
    return sum((x-m)**2 for x in values)/len(values)''','Subtract the mean, square, then average.')
add('standardize','Z-score Standardization','Math & NumPy','Easy','values','Return population z-scores. Constant input maps to all zeros.',[([[1,2,3]],[-math.sqrt(1.5),0,math.sqrt(1.5)])],[([[4,4]],[0,0]),([[]],[]),([[-1,1]],[-1,1])],'''import math
def solve(values):
    if not values: return []
    m=sum(values)/len(values); s=math.sqrt(sum((x-m)**2 for x in values)/len(values))
    return [(x-m)/s if s else 0 for x in values]''','Use population standard deviation.')
add('softmax','Numerically Stable Softmax','Deep Learning','Medium','logits','Return softmax probabilities. Avoid overflow for large logits; [] maps to [].',[([[0,0]],[.5,.5])],[([[1000,1000]],[.5,.5]),([[0,math.log(3)]],[.25,.75]),([[]],[])],'''import math
def solve(logits):
    if not logits: return []
    m=max(logits); ex=[math.exp(x-m) for x in logits]; s=sum(ex)
    return [x/s for x in ex]''','Subtract the maximum logit before exponentiation.')
add('sigmoid','Stable Sigmoid','Deep Learning','Easy','x','Return logistic sigmoid of a scalar without overflow for large magnitudes.',[([0],.5)],[([1000],1),([-1000],0),([math.log(3)],.75)],'''import math
def solve(x):
    if x>=0: return 1/(1+math.exp(-x))
    e=math.exp(x); return e/(1+e)''','Use different algebraic expressions for positive and negative inputs.')
add('gradient-descent','Quadratic Gradient Descent','Machine Learning','Easy','x, lr, steps','Minimize f(x)=x² using steps updates x ← x - lr*2*x. Return final x.',[([10,.1,2],6.4)],[([5,.5,1],0),([-10,.1,1],-8),([3,.2,0],3)],'''def solve(x,lr,steps):
    for _ in range(steps): x-=lr*2*x
    return x''','The derivative of x² is 2x.')
add('mse','Mean Squared Error','Machine Learning','Easy','actual, predicted','Return mean squared error for equal-length arrays; empty arrays return 0.',[([[1,2],[2,4]],2.5)],[([[1],[1]],0),([[],[]],0),([[-1,2],[1,2]],2)],'''def solve(actual,predicted):
    return sum((a-b)**2 for a,b in zip(actual,predicted))/len(actual) if actual else 0''','Average squared residuals.')
add('linear-step','Linear Regression Gradient Step','Machine Learning','Medium','xs, ys, w, b, lr','Perform one full-batch gradient descent step for MSE on y=w*x+b. Return [new_w,new_b]. Nonempty data.',[([[1,2],[2,4],0,0,.1],[1,.6])],[([[1],[3],1,1,.5],[2,2]),([[0],[5],2,0,.1],[2,1]),([[1,-1],[1,-1],1,0,.2],[1,0])],'''def solve(xs,ys,w,b,lr):
    errors=[w*x+b-y for x,y in zip(xs,ys)]; n=len(xs)
    return [w-lr*2*sum(e*x for e,x in zip(errors,xs))/n,b-lr*2*sum(errors)/n]''','Compute both gradients using the original parameters.')
add('confusion','Binary Confusion Matrix','Machine Learning','Easy','actual, predicted','Return [TN, FP, FN, TP] for binary labels.',[([[0,0,1,1],[0,1,0,1]],[1,1,1,1])],[([[1,1],[1,1]],[0,0,0,2]),([[],[]],[0,0,0,0]),([[0,1],[1,1]],[0,1,0,1])],'''def solve(actual,predicted):
    counts=[0]*4
    for a,p in zip(actual,predicted): counts[2*a+p]+=1
    return counts''','Map a label pair to index 2*actual+predicted.')
add('f1','Binary F1 Score','Machine Learning','Easy','tp, fp, fn','Return F1, or 0 if the denominator is zero.',[([8,2,2],.8)],[([0,0,0],0),([3,0,0],1),([1,2,3],2/7)],'''def solve(tp,fp,fn):
    d=2*tp+fp+fn
    return 2*tp/d if d else 0''','Use the count-based F1 formula.')
add('knn','K-Nearest Neighbors','Machine Learning','Medium','points, labels, query, k','Predict label with k nearest points using squared Euclidean distance. Distance ties use input order, vote ties use smallest label. 1 <= k <= n.',[([[[0],[2],[9]],[0,0,1],[1],2],0)],[([[[0],[2]],[1,0],[1],1],1),([[[0],[1],[2]],[2,1,0],[1],2],1),([[[0,0],[3,4]],[2,1],[4,4],1],1)],'''from collections import Counter
def solve(points,labels,query,k):
    ids=sorted(range(len(points)),key=lambda i:sum((a-b)**2 for a,b in zip(points[i],query)))[:k]
    votes=Counter(labels[i] for i in ids)
    return min(votes,key=lambda x:(-votes[x],x))''','Squared distances preserve nearest-neighbor ordering.')
add('kmeans','K-means Assignment','Machine Learning','Medium','points, centroids','Assign each point to nearest centroid using squared Euclidean distance. Ties choose lowest index.',[([[[0,0],[9,9]],[[0,1],[10,10]]],[0,1])],[([[[1]],[[0],[2]]],[0]),([[],[[0]]],[]),([[[3],[4]],[[0],[5]]],[1,1])],'''def solve(points,centroids):
    return [min(range(len(centroids)),key=lambda i:sum((x-y)**2 for x,y in zip(p,centroids[i]))) for p in points]''','Compare squared distances to each center.')
add('relu','ReLU and Gradient','Deep Learning','Easy','xs','Return [ReLU values, derivatives]. Define derivative at zero as 0.',[([[-2,0,3]],[[0,0,3],[0,0,1]])],[([[]],[[],[]]),([[1,-1]],[[1,0],[1,0]]),([[0]],[[0],[0]])],'''def solve(xs):
    return [[max(0,x) for x in xs],[int(x>0) for x in xs]]''','ReLU is max(0,x).')
add('dense','Dense Layer Forward','Deep Learning','Medium','x, weights, bias','Compute x @ weights + bias, where x is a vector and weights is input_dim × output_dim.',[([[1,2],[[1,0],[0,2]],[1,1]],[2,5])],[([[3],[[2,-1]],[0,1]],[6,-2]),([[0],[[4]],[7]],[7]),([[1,-1],[[2],[3]],[1]],[0])],'''def solve(x,weights,bias):
    return [sum(x[i]*weights[i][j] for i in range(len(x)))+b for j,b in enumerate(bias)]''','Each output is a dot product plus bias.')
add('cross-entropy','Categorical Cross Entropy','Deep Learning','Medium','probs, labels','Return mean negative log probability of correct labels; clamp probability at 1e-12. Nonempty data.',[([[[.8,.2],[.1,.9]],[0,1]],-(math.log(.8)+math.log(.9))/2)],[([[[1,0]],[0]],0),([[[0,1]],[0]],-math.log(1e-12)),([[[.5,.5]],[1]],math.log(2))],'''import math
def solve(probs,labels):
    return -sum(math.log(max(1e-12,row[y])) for row,y in zip(probs,labels))/len(labels)''','Select the probability corresponding to each target class.')
add('clip-gradient','Gradient Norm Clipping','Deep Learning','Medium','grad, max_norm','Return vector scaled to L2 norm at most max_norm. max_norm is nonnegative.',[([[3,4],2],[1.2,1.6])],[([[1,0],2],[1,0]),([[0,0],1],[0,0]),([[-3,4],0],[0,0])],'''import math
def solve(grad,max_norm):
    n=math.sqrt(sum(g*g for g in grad)); s=min(1,max_norm/n) if n else 1
    return [g*s for g in grad]''','Use one common scaling factor for all components.')
add('adam-step','Adam Optimizer First Step','Deep Learning','Medium','w, grad, lr, eps','Compute first Adam update for one scalar with zero initial moments, bias correction enabled and positive eps.',[([1,2,.1,1e-8],1-.2/(2+1e-8))],[([2,-3,.01,1e-6],2+.03/(3+1e-6)),([5,0,.2,1e-8],5),([0,1,1,.1],-1/1.1)],'''def solve(w,grad,lr,eps):
    return w-lr*grad/(abs(grad)+eps)''','At the first step, corrected moments are g and g².')
add('attention','Scaled Dot-Product Attention','Transformers & LLMs','Hard','q, keys, values','One query vector, n key vectors and n value vectors. Return softmax(q·keys/sqrt(d)) weighted value sum. Nonempty keys, d>0.',[([[0,0],[[1,0],[0,1]],[[2,4],[4,8]]],[3,6])],[([[1],[[0],[0]],[[1],[3]]],[2]),([[1],[[0],[math.log(3)]],[[0],[4]]],[3]),([[1,2],[[3,4]],[[9,8]]],[9,8])],'''import math
def solve(q,keys,values):
    scores=[sum(a*b for a,b in zip(q,k))/math.sqrt(len(q)) for k in keys]
    e=[math.exp(s-max(scores)) for s in scores]; total=sum(e)
    return [sum(w*v[j] for w,v in zip(e,values))/total for j in range(len(values[0]))]''','Compute stable softmax over keys, then weighted sum.')
add('causal-mask','Causal Attention Mask','Transformers & LLMs','Easy','n','Return n×n integer matrix where 1 means a token may attend to the column token, including itself.',[([3],[[1,0,0],[1,1,0],[1,1,1]])],[([0],[]),([1],[[1]]),([2],[[1,0],[1,1]])],'''def solve(n):
    return [[int(j<=i) for j in range(n)] for i in range(n)]''','Future positions must be masked.')
add('top-k','Top-k Decoding','Transformers & LLMs','Medium','logits, k','Return normalized probabilities after retaining top k logits; tie-break by lower index. Return zeros if k=0.',[([[0,0,0],2],[.5,.5,0])],[([[1,2,3],1],[0,0,1]),([[0,math.log(3)],2],[.25,.75]),([[1,2],0],[0,0])],'''import math
def solve(logits,k):
    if not logits or k<=0: return [0]*len(logits)
    ids=sorted(range(len(logits)),key=lambda i:(-logits[i],i))[:k]
    m=max(logits[i] for i in ids); ex={i:math.exp(logits[i]-m) for i in ids}; s=sum(ex.values())
    return [ex.get(i,0)/s for i in range(len(logits))]''','Mask every token outside the selected set.')
add('kv-memory','KV Cache Memory','LLM Optimization','Medium','layers, tokens, kv_heads, head_dim, bytes_per_value, batch','Return KV cache bytes for dense uncompressed storage, counting keys and values. Ignore metadata.',[([2,10,4,8,2,1],2560)],[([32,1024,8,128,2,1],134217728),([1,0,1,1,2,3],0),([1,2,1,3,4,5],240)],'''def solve(layers,tokens,kv_heads,head_dim,bytes_per_value,batch):
    return 2*layers*tokens*kv_heads*head_dim*bytes_per_value*batch''','Both K and V must be stored for each layer and token.')
add('api-cost','LLM API Cost Calculator','LLM Optimization','Easy','input_tokens, output_tokens, input_price, output_price','Return total cost in dollars. Prices are USD per million tokens.',[([1000,500,2,8],.006)],[([1000000,1000000,1,3],4),([0,0,1,1],0),([500000,0,2,9],1)],'''def solve(input_tokens,output_tokens,input_price,output_price):
    return (input_tokens*input_price+output_tokens*output_price)/1e6''','Input and output may have different prices.')
add('token-budget','Context Token Budget','Prompt & Context','Medium','window, reserved, chunks','Chunks are ordered by priority and given as token lengths. Greedily include any chunk that fits remaining budget; skip oversized chunks. Return indices.',[([100,20,[50,40,30]],[0,2])],[([10,10,[1,0]],[1]),([20,0,[21,20]],[1]),([100,20,[]],[])],'''def solve(window,reserved,chunks):
    left=max(0,window-reserved); out=[]
    for i,n in enumerate(chunks):
        if n<=left: out.append(i); left-=n
    return out''','Track available tokens after reserving output and system space.')
add('model-router','Budget-Aware Model Routing','LLM Optimization','Medium','models, budget, min_quality','Each model is [name, cost, quality]. Select cheapest eligible model with quality >= minimum and cost <= budget. Ties use alphabetical name. Return null if none.',[([[['a',.02,.9],['b',.01,.8]],.03,.85],'a')],[([[['z',1,1],['a',1,1]],1,1],'a'),([[],1,0],None),([[['x',2,1]],1,.1],None)],'''def solve(models,budget,min_quality):
    eligible=[m for m in models if m[1]<=budget and m[2]>=min_quality]
    return min(eligible,key=lambda m:(m[1],m[0]))[0] if eligible else None''','Filter before sorting by cost.')
add('p95','P95 Latency','LLM Optimization','Easy','latencies','Return nearest-rank P95: sorted values at ceil(0.95*n)-1. Empty returns 0.',[([list(range(1,21))],19)],[([[8]],8),([[]],0),([[5,2,1]],5)],'''import math
def solve(latencies):
    return sorted(latencies)[math.ceil(.95*len(latencies))-1] if latencies else 0''','Use nearest-rank percentile, not interpolation.')
add('chunking','Overlapping Text Chunks','RAG & Retrieval','Medium','tokens, size, overlap','Return consecutive token chunks with overlap. Stop after first chunk that reaches end. Invalid size or overlap returns [].',[([['a','b','c','d','e'],3,1],[['a','b','c'],['c','d','e']])],[([[1,2],4,1],[[1,2]]),([[1,2],2,2],[]),([[1,2,3,4],2,0],[[1,2],[3,4]])],'''def solve(tokens,size,overlap):
    if size<=0 or overlap<0 or overlap>=size: return []
    out=[]
    for i in range(0,len(tokens),size-overlap):
        out.append(tokens[i:i+size])
        if i+size>=len(tokens): break
    return out''','Stride equals size minus overlap.')
add('rrf','Reciprocal Rank Fusion','RAG & Retrieval','Medium','rankings, k','Combine unique ranked document IDs per ranking using sum 1/(k+rank), 1-indexed rank. Return IDs sorted by descending score then alphabetically. k>0.',[([[['a','b'],['b','c']],60],['b','a','c'])],[([[['b','a'],['a','b']],1],['a','b']),([[],60],[]),([[['z'],['a']],2],['a','z'])],'''from collections import defaultdict
def solve(rankings,k):
    scores=defaultdict(float)
    for ranking in rankings:
        for i,d in enumerate(ranking,1): scores[d]+=1/(k+i)
    return sorted(scores,key=lambda d:(-scores[d],d))''','Ranks, not raw similarity scores, are fused.')
add('recall-k','Recall at K','RAG & Retrieval','Easy','retrieved, relevant, k','Return fraction of unique relevant documents appearing in first k retrieved IDs. Empty relevant set returns 0. k>=0.',[([['a','b','c'],['b','d'],2],.5)],[([['a','a'],['a','b'],2],.5),([['x'],[],1],0),([['a'],['a'],0],0)],'''def solve(retrieved,relevant,k):
    r=set(relevant)
    return len(set(retrieved[:k])&r)/len(r) if r else 0''','Use set intersection to avoid double counting.')
add('mrr','Mean Reciprocal Rank','AI Evaluation','Easy','rankings, relevant_sets','Return mean reciprocal rank of first relevant hit per query. Missing hit contributes zero. Empty query set returns 0.',[([[['a','b'],['c']], [['b'],['c']]],.75)],[([[['x']],[['y']]],0),([[],[]],0),([[['a','b','c']],[['c']]],1/3)],'''def solve(rankings,relevant_sets):
    if not rankings: return 0
    return sum(next((1/i for i,d in enumerate(r,1) if d in rel),0) for r,rel in zip(rankings,relevant_sets))/len(rankings)''','Only the first relevant hit matters for each query.')
add('ndcg','NDCG at K','AI Evaluation','Hard','gains, k','Gains are nonnegative relevance grades in predicted order. Return DCG/ideal DCG using (2^gain-1)/log2(rank+1). Zero ideal returns 0.',[([[3,2,1],3],1)],[([[0,3],2],1/math.log2(3)),([[0,0],2],0),([[1,3],1],1/7)],'''import math
def solve(gains,k):
    def dcg(a): return sum((2**g-1)/math.log2(i+2) for i,g in enumerate(a[:k]))
    ideal=dcg(sorted(gains,reverse=True))
    return dcg(gains)/ideal if ideal else 0''','Normalize by the best possible ordering.')
add('dedup','Stable Document Deduplication','Data Engineering','Easy','docs','Return the first occurrence of every exact string after normalizing case and whitespace for comparison. Preserve original first strings.',[([[' Hello  World ','hello world','Other']],[' Hello  World ','Other'])],[([[]],[]),([['A','a',' A ']],['A']),([['x\ny','x y','z']],['x\ny','z'])],'''def solve(docs):
    seen=set(); out=[]
    for d in docs:
        key=' '.join(d.lower().split())
        if key not in seen: seen.add(key); out.append(d)
    return out''','Canonicalize only for comparison.')
add('iou','Bounding Box IoU','Computer Vision','Medium','a, b','Each box [x1,y1,x2,y2] is valid continuous-coordinate rectangle. Return intersection over union, or 0 for zero union.',[([[0,0,2,2],[1,1,3,3]],1/7)],[([[0,0,1,1],[0,0,1,1]],1),([[0,0,1,1],[2,2,3,3]],0),([[0,0,0,0],[0,0,0,0]],0)],'''def solve(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
    return inter/u if u else 0''','Compute overlapping width and height, then union.')
add('nms','Non-Maximum Suppression','Computer Vision','Hard','boxes, scores, threshold','Return retained indices sorted by descending score (ties by lower index). Suppress boxes with IoU strictly greater than threshold.',[([[[0,0,2,2],[0,0,2,2],[5,5,6,6]],[.9,.8,.7],.5],[0,2])],[([[[0,0,1,1],[0,0,1,1]],[.5,.5],1],[0,1]),([[],[],.5],[]),([[[0,0,1,1],[2,2,3,3]],[.1,.9],0],[1,0])],'''def solve(boxes,scores,threshold):
    def iou(a,b):
        inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
        u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
        return inter/u if u else 0
    keep=[]
    for i in sorted(range(len(boxes)),key=lambda i:(-scores[i],i)):
        if all(iou(boxes[i],boxes[j])<=threshold for j in keep): keep.append(i)
    return keep''','Greedily keep the highest confidence box.')
add('retry','Exponential Backoff Schedule','Agents & MCP','Easy','attempts, base, cap','Return retry delays for attempts retries: min(cap, base*2^i), starting i=0.',[([4,1,5],[1,2,4,5])],[([0,1,5],[]),([3,10,2],[2,2,2]),([3,.5,4],[.5,1,2])],'''def solve(attempts,base,cap):
    return [min(cap,base*2**i) for i in range(attempts)]''','Cap the exponential delay. Production systems also use jitter.')
add('tool-validation','Validate Tool Arguments','Agents & MCP','Medium','args, schema','schema maps field names to one of string, integer, boolean, number. All fields required, no extras; boolean is not integer or number. Return boolean.',[([{'city':'Jaipur','days':2},{'city':'string','days':'integer'}],True)],[([{'x':True},{'x':'integer'}],False),([{'x':1,'y':2},{'x':'number'}],False),([{'x':1.5},{'x':'number'}],True)],'''def solve(args,schema):
    types={'string':(str,), 'integer':(int,), 'boolean':(bool,), 'number':(int,float)}
    return set(args)==set(schema) and all(type(args[k]) in types[schema[k]] for k in schema)''','Check exact JSON types; bool subclasses int in Python.')
add('idempotency','Idempotent Tool Calls','Agents & MCP','Medium','events','Events are [id, payload]. Return payloads in order, processing only the first occurrence of each id.',[([[['a','email'],['a','duplicate'],['b','save']]],['email','save'])],[([[]],[]),([[['x',1],['y',1]]],[1,1]),([[['a',None],['a',2]]],[None])],'''def solve(events):
    seen=set(); out=[]
    for key,value in events:
        if key not in seen: seen.add(key); out.append(value)
    return out''','Use the request identifier rather than payload equality.')
add('circuit-breaker','Circuit Breaker Simulation','Production & Security','Medium','successes, threshold','Return status after each request result (true=success). Open permanently after threshold consecutive failures; subsequent results ignored. Return list of closed/open strings. threshold>=1.',[([[False,True,False,False,True],2],['closed','closed','closed','open','open'])],[([[False],1],['open']),([[],2],[]),([[True,False,True],2],['closed','closed','closed'])],'''def solve(successes,threshold):
    count=0; opened=False; out=[]
    for s in successes:
        if not opened:
            count=0 if s else count+1
            opened=count>=threshold
        out.append('open' if opened else 'closed')
    return out''','The simplified breaker has no half-open recovery.')
add('rate-limit','Fixed Window Rate Limiter','Production & Security','Medium','timestamps, limit, window','Sorted nonnegative integer timestamps in seconds. Allow at most limit requests per aligned window floor(t/window), return booleans. window>0.',[([[0,1,2,10],2,10],[True,True,False,True])],[([[0,0],0,10],[False,False]),([[],1,2],[]),([[9,10,19,20],1,10],[True,True,False,True])],'''from collections import defaultdict
def solve(timestamps,limit,window):
    counts=defaultdict(int); out=[]
    for t in timestamps:
        w=t//window; ok=counts[w]<limit; out.append(ok)
        if ok: counts[w]+=1
    return out''','Count accepted requests per aligned window.')
add('schema-json','Structured JSON Output Validation','Prompt & Context','Medium','raw','Parse JSON string. Return true only for an object with exactly category and confidence, category one of billing/technical/general, confidence a number in [0,1] (not bool).',[(['{"category":"billing","confidence":0.8}'],True)],[(['{"category":"billing","confidence":true}'],False),(['not json'],False),(['{"category":"other","confidence":0.2}'],False)],'''import json
def solve(raw):
    try: x=json.loads(raw)
    except (ValueError,TypeError): return False
    return type(x) is dict and set(x)=={'category','confidence'} and x['category'] in ['billing','technical','general'] and type(x['confidence']) in (int,float) and 0<=x['confidence']<=1''','Validate shape, enum, exact type and range after parsing.')
add('citations','Citation Allowlist','Production & Security','Easy','cited, retrieved','Return cited IDs that are not in retrieved allowlist, preserving first occurrence order without duplicates.',[([['doc1','doc3','doc3'],['doc1']],['doc3'])],[([[],[]],[]),([['a','b'],['a','b']],[]),([['z','a'],[]],['z','a'])],'''def solve(cited,retrieved):
    allowed=set(retrieved); seen=set(); out=[]
    for x in cited:
        if x not in allowed and x not in seen: seen.add(x); out.append(x)
    return out''','An allowlist validates IDs, not factual entailment.')
add('wer','Word Error Rate','Voice & Multimodal','Hard','reference, hypothesis','Lists of word tokens. Return Levenshtein edit distance divided by reference length. If reference is empty return hypothesis length.',[([['hello','world'],['hello','there']],.5)],[([[],['x']],1),([['a','b'],[]],1),([['a'],['a','b','c']],2)],'''def solve(reference,hypothesis):
    prev=list(range(len(hypothesis)+1))
    for i,a in enumerate(reference,1):
        cur=[i]
        for j,b in enumerate(hypothesis,1): cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(a!=b)))
        prev=cur
    return prev[-1]/len(reference) if reference else len(hypothesis)''','Use edit distance dynamic programming.')
add('quantize','Symmetric INT8 Quantization','AI Infrastructure','Medium','values','Return [scale, quantized values]. scale=max(abs(values))/127; use Python round (ties to even), clamp [-127,127]. All-zero or empty input scale=1.',[([[-2,0,2]],[2/127,[-127,0,127]])],[([[0,0]],[1,[0,0]]),([[]],[1,[]]),([[1,2]],[2/127,[64,127]])],'''def solve(values):
    m=max((abs(x) for x in values),default=0); s=m/127 if m else 1
    return [s,[max(-127,min(127,round(x/s))) for x in values]]''','Symmetric quantization maps the largest magnitude to 127.')
add('batching','Greedy Token Batching','AI Infrastructure','Medium','lengths, max_tokens','Process requests in given order. Batch cost is max length × batch size (padding). Each length <= max_tokens. Return list of batches as original indices.',[([[2,3,4,1],6],[[0,1],[2],[3]])],[([[],10],[]),([[5,5,5],10],[[0,1],[2]]),([[1,1,1],3],[[0,1,2]])],'''def solve(lengths,max_tokens):
    batches=[]; current=[]; m=0
    for i,n in enumerate(lengths):
        if current and max(m,n)*(len(current)+1)>max_tokens:
            batches.append(current); current=[]; m=0
        current.append(i); m=max(m,n)
    if current: batches.append(current)
    return batches''','Check padded batch cost, not sum of lengths.')
add('sql-aggregation','SQL Grouped Event Counts','Data Engineering','Medium','rows','Rows are [user_id, event_type]. Use SQLite or Python to return [user_id, count] for users with at least two login events, sorted by user_id.',[([[['u1','login'],['u2','view'],['u1','login']]], [['u1',2]])],[([[]],[]),([[['b','login'],['a','login'],['b','login'],['a','login']]],[['a',2],['b',2]]),([[['x','login'],['x','view']]],[])],'''import sqlite3
def solve(rows):
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE events (user_id TEXT, event_type TEXT)')
    db.executemany('INSERT INTO events VALUES (?,?)',rows)
    result=db.execute("SELECT user_id, COUNT(*) FROM events WHERE event_type='login' GROUP BY user_id HAVING COUNT(*)>=2 ORDER BY user_id").fetchall()
    db.close(); return [list(r) for r in result]''','Filter events before grouping; HAVING filters groups.')
add('ab-lift','A/B Relative Lift','AI Evaluation','Easy','control_success, control_total, variant_success, variant_total','Return relative lift (variant rate/control rate)-1. Return null if totals are zero or control rate is zero.',[([10,100,15,100],.5)],[([0,10,1,10],None),([1,0,1,10],None),([5,10,5,10],0)],'''def solve(control_success,control_total,variant_success,variant_total):
    if not control_total or not variant_total or not control_success: return None
    return (variant_success/variant_total)/(control_success/control_total)-1''','Relative lift is not absolute percentage-point change.')

import pickle
cp = pickle.load(open('checkpoint.pkl', 'rb'))
gen = cp["generation"]
print(f'Checkpoint generation: {gen}')
